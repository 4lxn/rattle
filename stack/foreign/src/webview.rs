//! A window with the system's web view on macOS: AppKit and WebKit, called through the Objective-C runtime.
//!
//! `run` opens one window, asks the caller for every page and file the view loads, and returns when the
//! window is closed. Nothing here listens on a port: the view asks for URLs of the program's own scheme, and
//! WebKit hands each request to this process on the main thread. What to answer, and which links the view may
//! follow, belong to the caller (`ui_desktop::host`); one thing is decided here, that closing the window ends
//! the event loop. `picture` does the same with no window on the screen, and returns what the page looks like
//! when the caller says so.
//!
//! The frameworks are opened with `dlopen` when `run` is called, not linked: every program that uses `crypto`
//! links this crate, and none of them should load WebKit.
//!
//! Every Objective-C object here is used on the main thread only: `run` refuses any other thread, and AppKit
//! and WebKit call the methods below on the main thread.

use std::cell::{Cell, RefCell};
use std::ffi::{CStr, c_char, c_int, c_ulong, c_void};
use std::mem::transmute;
use std::ptr::{null, null_mut};

pub mod offscreen;

/// The window to open.
pub struct Window<'a> {
    pub title: &'a str,
    /// Of the content, without the title bar, in points.
    pub size: (f64, f64),
    /// The smallest content size the user can drag the window to.
    pub min_size: (f64, f64),
    pub resizable: bool,
    /// `false` keeps the window off the screen and the program out of the Dock; the page still runs.
    pub visible: bool,
    /// The scheme `serve` answers for, lowercase and not one that WebKit handles itself (`http`, `file`).
    pub scheme: &'a str,
    /// The first page, a URL of `scheme`.
    pub url: &'a str,
    /// Asked before the view goes to a URL; `true` when the user clicked a link to it.
    pub follow: fn(&str, bool) -> Follow,
}

/// What to do with a URL the page wants to go to.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Follow {
    /// Open it in the view.
    Here,
    /// Leave the page as it is and give the URL to the system, which opens the program it belongs to.
    Outside,
    /// Do nothing.
    Refuse,
}

/// What the page asked for.
pub struct Request<'a> {
    pub method: &'a str,
    pub url: &'a str,
    pub body: &'a [u8],
}

pub struct Response {
    pub status: u16,
    pub content_type: String,
    pub body: Vec<u8>,
}

/// Answers one request.
pub type Serve = dyn FnMut(&Request<'_>) -> Response;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Error {
    /// AppKit only works on the program's main thread.
    NotMainThread,
    /// `run` was called again while a window is open.
    AlreadyRunning,
    /// AppKit or WebKit could not be opened.
    NoFramework,
    /// The page stopped or `quit` was called before there was a picture, or a side of it is over `MAX_SIDE`.
    NoPicture,
}

/// The longest side of a picture, in pixels.
pub const MAX_SIDE: usize = 16_384;

/// What a page looks like: `width * height` pixels of red, green, blue and opacity in sRGB, one byte each, from
/// the top left, row by row.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Picture {
    pub width: usize,
    pub height: usize,
    pub rgba: Vec<u8>,
}

type Id = *mut c_void;
type Sel = *const c_void;
type Class = *mut c_void;
type Method = *const c_void;

#[repr(C)]
#[derive(Clone, Copy)]
struct Point {
    x: f64,
    y: f64,
}

#[repr(C)]
#[derive(Clone, Copy)]
struct Rect {
    origin: Point,
    size: Point,
}

/// The head of a block, by the published block ABI: the function comes after the class and two words.
#[repr(C)]
struct Block {
    class: *const c_void,
    flags: c_int,
    reserved: c_int,
    invoke: unsafe extern "C" fn(*mut Block, isize),
}

/// The block `takeSnapshotWithConfiguration:completionHandler:` calls. WebKit copies `size` bytes of it, so
/// `run` goes with the copy; there is nothing in it to retain.
#[repr(C)]
struct Snapshot {
    class: *const c_void,
    flags: c_int,
    reserved: c_int,
    invoke: unsafe extern "C" fn(*mut Snapshot, Id, Id),
    about: *const About,
    /// The run that asked, by `RUNS`.
    run: usize,
}

#[repr(C)]
struct About {
    reserved: c_ulong,
    size: c_ulong,
}
static ABOUT: About = About { reserved: 0, size: size_of::<Snapshot>() as c_ulong };

#[link(name = "objc", kind = "dylib")]
unsafe extern "C" {
    fn objc_getClass(name: *const c_char) -> Class;
    fn objc_allocateClassPair(parent: Class, name: *const c_char, extra: usize) -> Class;
    fn objc_registerClassPair(class: Class);
    fn class_addMethod(class: Class, name: Sel, method: Method, types: *const c_char) -> bool;
    fn sel_registerName(name: *const c_char) -> Sel;
    fn objc_autoreleasePoolPush() -> *mut c_void;
    fn objc_autoreleasePoolPop(pool: *mut c_void);
}

unsafe extern "C" {
    fn dlopen(path: *const c_char, mode: c_int) -> *mut c_void;
    fn dlsym(library: *mut c_void, name: *const c_char) -> *mut c_void;
    static _NSConcreteStackBlock: [*const c_void; 32];
}
const RTLD_LAZY: c_int = 1;

// `objc_msgSend` has no one signature: each call has to go through the exact type of the method it reaches.
// One declaration for each shape used below, named after its arguments.
#[allow(clashing_extern_declarations)]
unsafe extern "C" {
    #[link_name = "objc_msgSend"]
    fn send(to: Id, sel: Sel) -> Id;
    #[link_name = "objc_msgSend"]
    fn send_id(to: Id, sel: Sel, a: Id) -> Id;
    #[link_name = "objc_msgSend"]
    fn send_id_id(to: Id, sel: Sel, a: Id, b: Id) -> Id;
    #[link_name = "objc_msgSend"]
    fn send_id_block(to: Id, sel: Sel, a: Id, b: *const Snapshot) -> Id;
    #[link_name = "objc_msgSend"]
    fn send_rect_id_id(to: Id, sel: Sel, a: *const Rect, b: Id, c: Id) -> Id;
    #[link_name = "objc_msgSend"]
    fn send_id_bool(to: Id, sel: Sel, a: Id, b: bool) -> Id;
    #[link_name = "objc_msgSend"]
    fn send_id_sel_id(to: Id, sel: Sel, a: Id, b: Sel, c: Id) -> Id;
    #[link_name = "objc_msgSend"]
    fn send_int(to: Id, sel: Sel, a: isize) -> Id;
    #[link_name = "objc_msgSend"]
    fn send_bool(to: Id, sel: Sel, a: bool) -> Id;
    #[link_name = "objc_msgSend"]
    fn send_point(to: Id, sel: Sel, a: Point) -> Id;
    #[link_name = "objc_msgSend"]
    fn send_rect_id(to: Id, sel: Sel, a: Rect, b: Id) -> Id;
    #[link_name = "objc_msgSend"]
    fn send_rect_style(to: Id, sel: Sel, a: Rect, style: usize, backing: usize, defer: bool) -> Id;
    #[link_name = "objc_msgSend"]
    fn send_bytes(to: Id, sel: Sel, bytes: *const u8, length: usize) -> Id;
    #[link_name = "objc_msgSend"]
    fn send_bytes_int(to: Id, sel: Sel, bytes: *const u8, length: usize, a: usize) -> Id;
    #[link_name = "objc_msgSend"]
    fn send_id_int_id_id(to: Id, sel: Sel, a: Id, b: isize, c: Id, d: Id) -> Id;
    #[link_name = "objc_msgSend"]
    fn send_event(
        to: Id, sel: Sel, kind: usize, at: Point, flags: usize, time: f64, window: isize, context: Id, subtype: i16,
        data1: isize, data2: isize,
    ) -> Id;
    #[link_name = "objc_msgSend"]
    fn send_for_bool(to: Id, sel: Sel) -> bool;
    #[link_name = "objc_msgSend"]
    fn send_for_int(to: Id, sel: Sel) -> isize;
    #[link_name = "objc_msgSend"]
    fn send_for_bytes(to: Id, sel: Sel) -> *const u8;
}

thread_local! {
    static SERVE: RefCell<Option<Box<Serve>>> = const { RefCell::new(None) };
    static RUNNING: Cell<bool> = const { Cell::new(false) };
    static FOLLOW: Cell<fn(&str, bool) -> Follow> = const { Cell::new(refuse) };
    /// The size of the picture to take, and the view to take it of; none for a window that is only shown.
    static WANTED: Cell<Option<(usize, usize)>> = const { Cell::new(None) };
    static VIEW: Cell<Id> = const { Cell::new(null_mut()) };
    static TAKEN: RefCell<Option<Picture>> = const { RefCell::new(None) };
    /// How many times a window was opened, so that a late picture of an earlier one is known.
    static RUNS: Cell<usize> = const { Cell::new(0) };
    /// Whether the view is an `offscreen` one, whose event loop belongs to the host program.
    static HOSTED: Cell<bool> = const { Cell::new(false) };
    /// Whether `quit` was called for that view.
    static ENDED: Cell<bool> = const { Cell::new(false) };
}

fn refuse(_: &str, _: bool) -> Follow {
    Follow::Refuse
}

fn class(name: &CStr) -> Class {
    // SAFETY: `name` is a C string; an unknown name gives null.
    unsafe { objc_getClass(name.as_ptr()) }
}

fn sel(name: &CStr) -> Sel {
    // SAFETY: `name` is a C string, which the runtime copies.
    unsafe { sel_registerName(name.as_ptr()) }
}

/// An `NSString` with this text, released with the current pool.
fn string(text: &str) -> Id {
    const UTF8: usize = 4;
    // SAFETY: `NSString` copies `length` bytes, all inside `text`, and a `str` is valid UTF-8.
    unsafe {
        let new = send(class(c"NSString"), sel(c"alloc"));
        let new = send_bytes_int(new, sel(c"initWithBytes:length:encoding:"), text.as_ptr(), text.len(), UTF8);
        send(new, sel(c"autorelease"))
    }
}

/// The text of an `NSString`; empty for null.
///
/// # Safety
/// `from` is null or an `NSString`.
unsafe fn text(from: Id) -> String {
    // SAFETY: by the contract. `UTF8String` is null or a C string that lives as long as the pool.
    unsafe {
        let start = send_for_bytes(from, sel(c"UTF8String"));
        if start.is_null() { String::new() } else { CStr::from_ptr(start.cast()).to_string_lossy().into_owned() }
    }
}

/// `webView:startURLSchemeTask:`: the view wants something from the program.
unsafe extern "C" fn start_task(_: Id, _: Sel, _: Id, task: Id) {
    // SAFETY: WebKit passes a live task on the main thread. Its request, URL, method and body live as long as
    // it; `bytes` points at `length` bytes of the body, which this function only reads before it returns, and
    // is null only for an empty one. The task gets its response, its data and its end once each, in that
    // order, before this method returns, so WebKit cannot have stopped it in between.
    unsafe {
        let request = send(task, sel(c"request"));
        let url = send(request, sel(c"URL"));
        let (method, address) = (text(send(request, sel(c"HTTPMethod"))), text(send(url, sel(c"absoluteString"))));
        let data = send(request, sel(c"HTTPBody"));
        let (bytes, length) = (send_for_bytes(data, sel(c"bytes")), send_for_int(data, sel(c"length")));
        let body = if bytes.is_null() { &[] } else { std::slice::from_raw_parts(bytes, length as usize) };
        let request = Request { method: &method, url: &address, body };
        let answer = SERVE.with(|serve| match serve.try_borrow_mut().as_deref_mut() {
            Ok(Some(serve)) => serve(&request),
            // The window is closing, or a request arrived while another is being answered.
            _ => Response { status: 503, content_type: "text/plain".to_owned(), body: Vec::new() },
        });
        let fields = send(class(c"NSMutableDictionary"), sel(c"dictionary"));
        let set = sel(c"setObject:forKey:");
        send_id_id(fields, set, string(&answer.content_type), string("Content-Type"));
        send_id_id(fields, set, string("no-store"), string("Cache-Control"));
        let response = send(class(c"NSHTTPURLResponse"), sel(c"alloc"));
        let init = sel(c"initWithURL:statusCode:HTTPVersion:headerFields:");
        let response = send_id_int_id_id(response, init, url, answer.status as isize, string("HTTP/1.1"), fields);
        let response = send(response, sel(c"autorelease"));
        let data = sel(c"dataWithBytes:length:");
        let data = send_bytes(class(c"NSData"), data, answer.body.as_ptr(), answer.body.len());
        send_id(task, sel(c"didReceiveResponse:"), response);
        send_id(task, sel(c"didReceiveData:"), data);
        send(task, sel(c"didFinish"));
    }
}

/// `webView:stopURLSchemeTask:`: nothing to stop, every task ends inside `start_task`.
unsafe extern "C" fn stop_task(_: Id, _: Sel, _: Id, _: Id) {}

/// `webView:decidePolicyForNavigationAction:decisionHandler:`.
unsafe extern "C" fn decide(_: Id, _: Sel, _: Id, action: Id, answer: *mut Block) {
    const CANCEL: isize = 0;
    const ALLOW: isize = 1;
    const LINK_ACTIVATED: isize = 0;
    // SAFETY: WebKit passes a live action and a block that takes one `NSInteger`, to be called once.
    unsafe {
        let url = send(send(action, sel(c"request")), sel(c"URL"));
        let address = text(send(url, sel(c"absoluteString")));
        // No target frame means a new window (`target="_blank"`), which this renderer does not open.
        let in_place = !send(action, sel(c"targetFrame")).is_null();
        let follow = FOLLOW.get()(&address, send_for_int(action, sel(c"navigationType")) == LINK_ACTIVATED);
        if follow == Follow::Outside {
            send_id(send(class(c"NSWorkspace"), sel(c"sharedWorkspace")), sel(c"openURL:"), url);
        }
        ((*answer).invoke)(answer, if in_place && follow == Follow::Here { ALLOW } else { CANCEL });
    }
}

/// Takes the picture that `picture` waits for, of the page as it is now. For `serve` to call when the page says
/// that it is ready; does nothing in a window that is only shown.
pub fn take() {
    let view = VIEW.get();
    if view.is_null() {
        return;
    }
    let block = Snapshot {
        class: (&raw const _NSConcreteStackBlock).cast(),
        flags: 0,
        reserved: 0,
        invoke: snapshot,
        about: &ABOUT,
        run: RUNS.get(),
    };
    // SAFETY: `VIEW` is only set on the main thread while the view lives, null asks for all of the view, and
    // WebKit copies the block before it returns.
    unsafe { send_id_block(view, sel(c"takeSnapshotWithConfiguration:completionHandler:"), null_mut(), &block) };
}

/// The view's picture is ready, or null when it could not be taken.
unsafe extern "C" fn snapshot(block: *mut Snapshot, image: Id, _: Id) {
    // SAFETY: WebKit passes its copy of the block that `take` made.
    if unsafe { (*block).run } != RUNS.get() {
        return;
    }
    if let Some((width, height)) = WANTED.take() {
        // SAFETY: `image` is null or a live `NSImage`.
        TAKEN.set(unsafe { pixels(image, width, height) });
        if !HOSTED.get() {
            quit();
        }
    }
}

/// Draws an image at this size, whatever the screen's own scale and colours are.
///
/// # Safety
/// `image` is null or an `NSImage`, on the main thread.
unsafe fn pixels(image: Id, width: usize, height: usize) -> Option<Picture> {
    const CORE_GRAPHICS: &CStr = c"/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics";
    const RGBA: u32 = 1; // kCGImageAlphaPremultipliedLast
    type Named = unsafe extern "C" fn(Id) -> Id;
    type Create = unsafe extern "C" fn(*mut u8, usize, usize, usize, usize, Id, u32) -> Id;
    type Draw = unsafe extern "C" fn(Id, Rect, Id);
    type Release = unsafe extern "C" fn(Id);
    let mut rgba = vec![0; width * height * 4];
    // SAFETY: each name is a function with the type it is given here, or a constant that holds a string, and
    // null is checked before any is used. The context writes `height` rows of `width * 4` bytes, which is all of
    // `rgba`, and is released before `rgba` moves. The image lives as long as the pool.
    unsafe {
        let whole = sel(c"CGImageForProposedRect:context:hints:");
        let image = send_rect_id_id(image, whole, null(), null_mut(), null_mut());
        let library = dlopen(CORE_GRAPHICS.as_ptr(), RTLD_LAZY);
        if image.is_null() || library.is_null() {
            return None;
        }
        let find = |name: &CStr| Some(dlsym(library, name.as_ptr())).filter(|found| !found.is_null());
        let named = transmute::<*mut c_void, Named>(find(c"CGColorSpaceCreateWithName")?);
        let create = transmute::<*mut c_void, Create>(find(c"CGBitmapContextCreate")?);
        let draw = transmute::<*mut c_void, Draw>(find(c"CGContextDrawImage")?);
        let release_context = transmute::<*mut c_void, Release>(find(c"CGContextRelease")?);
        let release_space = transmute::<*mut c_void, Release>(find(c"CGColorSpaceRelease")?);
        let space = named(*find(c"kCGColorSpaceSRGB")?.cast::<Id>());
        let context = create(rgba.as_mut_ptr(), width, height, 8, width * 4, space, RGBA);
        release_space(space);
        if context.is_null() {
            return None;
        }
        let all = Rect { origin: Point { x: 0.0, y: 0.0 }, size: Point { x: width as f64, y: height as f64 } };
        draw(context, all, image);
        release_context(context);
    }
    Some(Picture { width, height, rgba })
}

/// `webViewWebContentProcessDidTerminate:`: the page's process died. A window loads its page again, which is
/// what WebKit does when no delegate has this method; a picture is given up, not tried for ever.
unsafe extern "C" fn page_died(_: Id, _: Sel, view: Id) {
    if WANTED.take().is_some() && !HOSTED.get() {
        quit();
    } else {
        // SAFETY: WebKit passes the live view.
        unsafe { send(view, sel(c"reload")) };
    }
}

/// `windowWillClose:`.
unsafe extern "C" fn will_close(_: Id, _: Sel, _: Id) {
    quit();
}

/// `applicationWillTerminate:`: AppKit exits the process after this and `run` never returns, so what the
/// caller's closure owns is dropped here.
unsafe extern "C" fn will_terminate(_: Id, _: Sel, _: Id) {
    drop(SERVE.take());
}

/// The one object that is the scheme handler and every delegate. Its class is made on the first call.
fn delegate() -> Id {
    let name = c"OpenRattleWebView";
    let add = |to: Class, method: &CStr, code: Method, types: &CStr| {
        // SAFETY: `to` is a class being made; `code` has the arguments that `types` lists.
        unsafe { class_addMethod(to, sel(method), code, types.as_ptr()) };
    };
    // SAFETY: a class pair is registered once, after its methods; the object has no fields to set.
    unsafe {
        if class(name).is_null() {
            let new = objc_allocateClassPair(class(c"NSObject"), name.as_ptr(), 0);
            add(new, c"webView:startURLSchemeTask:", start_task as Method, c"v@:@@");
            add(new, c"webView:stopURLSchemeTask:", stop_task as Method, c"v@:@@");
            add(new, c"webView:decidePolicyForNavigationAction:decisionHandler:", decide as Method, c"v@:@@@?");
            add(new, c"webViewWebContentProcessDidTerminate:", page_died as Method, c"v@:@");
            add(new, c"windowWillClose:", will_close as Method, c"v@:@");
            add(new, c"applicationWillTerminate:", will_terminate as Method, c"v@:@");
            objc_registerClassPair(new);
        }
        send(class(name), sel(c"new"))
    }
}

/// The menu bar. macOS sends the usual shortcuts through it, so without an Edit menu Command-C does nothing
/// in a text field of the page.
fn menu(title: &str) -> Id {
    let (hide, quit) = (format!("Hide {title}"), format!("Quit {title}"));
    let menus: [(&str, &[(&str, &CStr, &str)]); 3] = [
        (title, &[(&hide, c"hide:", "h"), ("Show All", c"unhideAllApplications:", ""), (&quit, c"terminate:", "q")]),
        ("Edit", &[
            ("Undo", c"undo:", "z"), ("Redo", c"redo:", "Z"), ("Cut", c"cut:", "x"), ("Copy", c"copy:", "c"),
            ("Paste", c"paste:", "v"), ("Select All", c"selectAll:", "a"),
        ]),
        ("Window", &[("Minimize", c"performMiniaturize:", "m"), ("Close", c"performClose:", "w")]),
    ];
    // SAFETY: plain AppKit calls with the documented argument types; a menu keeps the items it is given.
    unsafe {
        let new = |name: &str| {
            let menu = send_id(send(class(c"NSMenu"), sel(c"alloc")), sel(c"initWithTitle:"), string(name));
            send(menu, sel(c"autorelease"))
        };
        let add = sel(c"addItemWithTitle:action:keyEquivalent:");
        let bar = new("");
        for (name, items) in menus {
            let menu = new(name);
            for (label, action, key) in items {
                send_id_sel_id(menu, add, string(label), sel(action), string(key));
            }
            let holder = send_id_sel_id(bar, add, string(name), null(), string(""));
            send_id(holder, sel(c"setSubmenu:"), menu);
        }
        bar
    }
}

/// Opens the window and shows `window.url`; every request the view makes goes to `serve`, on this thread.
/// Returns once the window is closed or `quit` is called. When the user quits the program instead (its menu,
/// the Dock, logging out), macOS ends the process: `serve` is dropped first, and `run` does not return.
pub fn run(window: &Window<'_>, serve: Box<Serve>) -> Result<(), Error> {
    open(window, serve, None)
}

/// The size of a picture of all of `window`, in pixels.
fn whole(window: &Window<'_>) -> Result<(usize, usize), Error> {
    // A float too large for `usize` becomes its largest value.
    let (width, height) = (window.size.0.ceil() as usize, window.size.1.ceil() as usize);
    let fits = (1..=MAX_SIDE).contains(&width) && (1..=MAX_SIDE).contains(&height);
    if fits { Ok((width, height)) } else { Err(Error::NoPicture) }
}

/// Loads `window.url` with nothing on the screen, whatever `window.visible` says, and returns what the page
/// looks like when `serve` calls `take`, one pixel for each point, in the light appearance. `serve` calls `quit`
/// instead when there is nothing to see. WebKit can say that a page has loaded before the modules it imports
/// have, so only the page knows when it is ready.
pub fn picture(window: &Window<'_>, serve: Box<Serve>) -> Result<Picture, Error> {
    let (width, height) = whole(window)?;
    let whole = Window { size: (width as f64, height as f64), visible: false, ..*window };
    open(&whole, serve, Some((width, height)))?;
    TAKEN.take().ok_or(Error::NoPicture)
}

/// Opens the frameworks and makes `serve` the one that answers. Only on the main thread, and for one view at a
/// time.
fn begin(window: &Window<'_>, serve: Box<Serve>) -> Result<(), Error> {
    const APP_KIT: &CStr = c"/System/Library/Frameworks/AppKit.framework/AppKit";
    const WEB_KIT: &CStr = c"/System/Library/Frameworks/WebKit.framework/WebKit";
    // SAFETY: `dlopen` gets C strings and its answer is checked, so `NSThread` exists.
    unsafe {
        if dlopen(APP_KIT.as_ptr(), RTLD_LAZY).is_null() || dlopen(WEB_KIT.as_ptr(), RTLD_LAZY).is_null() {
            return Err(Error::NoFramework);
        }
        if !send_for_bool(class(c"NSThread"), sel(c"isMainThread")) {
            return Err(Error::NotMainThread);
        }
    }
    if RUNNING.replace(true) {
        return Err(Error::AlreadyRunning);
    }
    SERVE.set(Some(serve));
    FOLLOW.set(window.follow);
    RUNS.set(RUNS.get() + 1);
    Ok(())
}

fn frame(window: &Window<'_>) -> Rect {
    Rect { origin: Point { x: 0.0, y: 0.0 }, size: Point { x: window.size.0, y: window.size.1 } }
}

/// A web view that asks `delegate` for its pages, for the caller to release.
///
/// # Safety
/// After `begin`, and `delegate` is what `delegate()` gave.
unsafe fn view(window: &Window<'_>, delegate: Id) -> Id {
    // SAFETY: by the contract the classes exist and the thread is the main one. The view keeps its configuration.
    unsafe {
        let config = send(class(c"WKWebViewConfiguration"), sel(c"new"));
        send_id_id(config, sel(c"setURLSchemeHandler:forURLScheme:"), delegate, string(window.scheme));
        let view = send(class(c"WKWebView"), sel(c"alloc"));
        let view = send_rect_id(view, sel(c"initWithFrame:configuration:"), frame(window), config);
        send(config, sel(c"release"));
        send_id(view, sel(c"setNavigationDelegate:"), delegate);
        view
    }
}

/// The light appearance: the user's dark mode would change the colours of a picture.
///
/// # Safety
/// `window` is an `NSWindow`, on the main thread.
unsafe fn light(window: Id) {
    // SAFETY: by the contract.
    unsafe {
        let light = send_id(class(c"NSAppearance"), sel(c"appearanceNamed:"), string("NSAppearanceNameAqua"));
        send_id(window, sel(c"setAppearance:"), light);
    }
}

/// Goes to `url`.
///
/// # Safety
/// `view` is a `WKWebView`, on the main thread.
unsafe fn load(view: Id, url: &str) {
    // SAFETY: by the contract.
    unsafe {
        let url = send_id(class(c"NSURL"), sel(c"URLWithString:"), string(url));
        send_id(view, sel(c"loadRequest:"), send_id(class(c"NSURLRequest"), sel(c"requestWithURL:"), url));
    }
}

fn open(window: &Window<'_>, serve: Box<Serve>, wanted: Option<(usize, usize)>) -> Result<(), Error> {
    // Titled, closable and minimizable; resizable is a bit of its own.
    const STYLE: usize = 1 | 2 | 4;
    const RESIZABLE: usize = 8;
    const BUFFERED: usize = 2;
    const REGULAR: isize = 0;
    const ACCESSORY: isize = 1;
    begin(window, serve)?;
    WANTED.set(wanted);
    // SAFETY: `begin` opened the frameworks, so every class below exists, and the thread is the main one, which
    // AppKit needs. Each message has the argument types of its documented method. The pool is popped after the
    // last use of anything autoreleased in it. The delegate outlives the window that points at it: it is never
    // released, and the window lets go of it before this returns.
    unsafe {
        let pool = objc_autoreleasePoolPush();
        let app = send(class(c"NSApplication"), sel(c"sharedApplication"));
        send_int(app, sel(c"setActivationPolicy:"), if window.visible { REGULAR } else { ACCESSORY });
        send_id(app, sel(c"setMainMenu:"), menu(window.title));
        let delegate = delegate();
        send_id(app, sel(c"setDelegate:"), delegate);

        let frame = frame(window);
        let view = send(view(window, delegate), sel(c"autorelease"));
        VIEW.set(if wanted.is_some() { view } else { null_mut() });

        let style = STYLE | if window.resizable { RESIZABLE } else { 0 };
        let shown = send(class(c"NSWindow"), sel(c"alloc"));
        let init = sel(c"initWithContentRect:styleMask:backing:defer:");
        let shown = send_rect_style(shown, init, frame, style, BUFFERED, false);
        send_bool(shown, sel(c"setReleasedWhenClosed:"), false);
        send_id(shown, sel(c"setTitle:"), string(window.title));
        send_point(shown, sel(c"setContentMinSize:"), Point { x: window.min_size.0, y: window.min_size.1 });
        send_id(shown, sel(c"setDelegate:"), delegate);
        send_id(shown, sel(c"setContentView:"), view);
        send_id(shown, sel(c"makeFirstResponder:"), view);
        send(shown, sel(c"center"));
        if wanted.is_some() {
            light(shown);
        }

        load(view, window.url);
        if window.visible {
            send_id(shown, sel(c"makeKeyAndOrderFront:"), null_mut());
            send_bool(app, sel(c"activateIgnoringOtherApps:"), true);
        }
        send(app, sel(c"run"));

        VIEW.set(null_mut());
        send_id(shown, sel(c"setDelegate:"), null_mut());
        send_id(view, sel(c"setNavigationDelegate:"), null_mut());
        send_id(app, sel(c"setDelegate:"), null_mut());
        send(shown, sel(c"close"));
        send(shown, sel(c"release"));
        objc_autoreleasePoolPop(pool);
    }
    drop(SERVE.take());
    WANTED.set(None);
    RUNNING.set(false);
    Ok(())
}

/// Ends the event loop, so that `run` closes the window and returns. Safe to call while a request is being
/// answered: the answer is delivered first. Does nothing when no window is open on this thread.
pub fn quit() {
    const APPLICATION_DEFINED: usize = 15;
    if !RUNNING.get() {
        return;
    }
    if HOSTED.get() {
        ENDED.set(true); // the event loop is not ours to end
        return;
    }
    // The loop can still finish a picture before it stops; that one is of an app that has quit.
    WANTED.set(None);
    let none = Point { x: 0.0, y: 0.0 };
    // SAFETY: `RUNNING` is only true on the main thread, after AppKit was opened. The loop looks at `stop:`
    // after its next event, so one is posted.
    unsafe {
        let app = send(class(c"NSApplication"), sel(c"sharedApplication"));
        send_id(app, sel(c"stop:"), null_mut());
        let kind = sel(c"otherEventWithType:location:modifierFlags:timestamp:windowNumber:context:subtype:data1:data2:");
        let event = send_event(class(c"NSEvent"), kind, APPLICATION_DEFINED, none, 0, 0.0, 0, null_mut(), 0, 0, 0);
        send_id_bool(app, sel(c"postEvent:atStart:"), event, true);
    }
}

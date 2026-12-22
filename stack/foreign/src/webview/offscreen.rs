//! The web view for a host program that has its own window and its own loop, such as a game (issue 346).
//!
//! `Offscreen` never shows a window and never runs `NSApplication`: the host asks it to `draw` into a buffer that
//! the host owns, and passes on the mouse and the keys. The program's own menu, delegate and place in the Dock stay
//! as they are. Waits by running the main thread's run loop, so what else the host put there runs too; it takes no
//! event from the host's own windows.

use super::*;
use std::time::{Duration, Instant};

/// How long one call waits for the page before it gives up.
pub const PATIENCE: Duration = Duration::from_secs(10);

// As in the parent: one declaration for each shape.
#[allow(clashing_extern_declarations)]
unsafe extern "C" {
    #[link_name = "objc_msgSend"]
    fn send_float(to: Id, sel: Sel, a: f64) -> Id;
    #[link_name = "objc_msgSend"]
    fn send_for_float(to: Id, sel: Sel) -> f64;
    #[link_name = "objc_msgSend"]
    fn send_mouse(
        to: Id, sel: Sel, kind: usize, at: Point, flags: usize, time: f64, window: isize, context: Id, number: isize,
        clicks: isize, pressure: f32,
    ) -> Id;
    #[link_name = "objc_msgSend"]
    fn send_key(
        to: Id, sel: Sel, kind: usize, at: Point, flags: usize, time: f64, window: isize, context: Id, text: Id,
        plain: Id, repeat: bool, code: u16,
    ) -> Id;
}

/// A page that is only ever drawn into the host's memory. Dropping it stops the page and drops `serve`, and
/// panics while `serve` runs. Stays on the main thread: its pointers make it neither `Send` nor `Sync`.
pub struct Offscreen {
    window: Id,
    view: Id,
    width: usize,
    height: usize,
    /// Whether the mouse button is down, which turns a move into a drag.
    down: bool,
}

/// What the window says to WebKit, which gives the keyboard only to a page whose window has it, and stops the
/// animations of one that nobody can see. The window itself is never put on the screen.
unsafe extern "C" fn yes(_: Id, _: Sel) -> bool {
    true
}

/// `occlusionState`: NSWindowOcclusionStateVisible.
unsafe extern "C" fn seen(_: Id, _: Sel) -> usize {
    1 << 1
}

/// `noResponderFor:`: a key that the page has no use for. AppKit would beep.
unsafe extern "C" fn unused(_: Id, _: Sel, _: Sel) {}

/// The class of the window. Made on the first call.
fn window_class() -> Class {
    let name = c"OpenRattleOffscreenWindow";
    // SAFETY: a class pair is registered once, after its methods, which have the documented types.
    unsafe {
        if class(name).is_null() {
            let new = objc_allocateClassPair(class(c"NSWindow"), name.as_ptr(), 0);
            for method in [c"isKeyWindow", c"canBecomeKeyWindow", c"isVisible"] {
                class_addMethod(new, sel(method), yes as Method, c"B@:".as_ptr());
            }
            class_addMethod(new, sel(c"noResponderFor:"), unused as Method, c"v@::".as_ptr());
            class_addMethod(new, sel(c"occlusionState"), seen as Method, c"Q@:".as_ptr());
            objc_registerClassPair(new);
        }
        class(name)
    }
}

impl Offscreen {
    /// Starts to load `window.url`. The sizes are rounded up; `visible`, `min_size` and `resizable` mean nothing here.
    pub fn open(window: &Window<'_>, serve: Box<Serve>) -> Result<Self, Error> {
        const BUFFERED: usize = 2;
        const BORDERLESS: usize = 0;
        let (width, height) = whole(window)?;
        let window = Window { size: (width as f64, height as f64), ..*window };
        begin(&window, serve)?;
        HOSTED.set(true);
        ENDED.set(false);
        WANTED.set(None);
        // SAFETY: after `begin` the classes exist and the thread is the main one. Each message has the argument types
        // of its documented method. The window and the view are kept until `drop` releases them.
        unsafe {
            let pool = objc_autoreleasePoolPush();
            // AppKit needs its application object, which is left as the host made it, or as it comes.
            send(class(c"NSApplication"), sel(c"sharedApplication"));
            let view = view(&window, delegate());
            let hidden = send(window_class(), sel(c"alloc"));
            let init = sel(c"initWithContentRect:styleMask:backing:defer:");
            let hidden = send_rect_style(hidden, init, frame(&window), BORDERLESS, BUFFERED, false);
            send_bool(hidden, sel(c"setReleasedWhenClosed:"), false);
            light(hidden);
            send_id(hidden, sel(c"setContentView:"), view);
            send_id(hidden, sel(c"makeFirstResponder:"), view);
            VIEW.set(view);
            load(view, window.url);
            objc_autoreleasePoolPop(pool);
            Ok(Self { window: hidden, view, width, height, down: false })
        }
    }

    pub fn size(&self) -> (usize, usize) {
        (self.width, self.height)
    }

    /// Whether `quit` was not called yet.
    pub fn is_open(&self) -> bool {
        !ENDED.get()
    }

    /// Runs the run loop until `done`, or until `PATIENCE` is over: `false`. Also `false` at once while `serve` runs,
    /// because the page waits for that answer.
    pub fn wait(&self, done: &dyn Fn() -> bool) -> bool {
        if SERVE.with(|serve| serve.try_borrow_mut().is_err()) {
            return false;
        }
        let end = Instant::now() + PATIENCE;
        while !done() {
            if Instant::now() >= end {
                return false;
            }
            // SAFETY: on the main thread, where `self` was made and has to stay. The pool holds the date.
            unsafe {
                let pool = objc_autoreleasePoolPush();
                let soon = send_float(class(c"NSDate"), sel(c"dateWithTimeIntervalSinceNow:"), 0.05);
                let run = send(class(c"NSRunLoop"), sel(c"currentRunLoop"));
                send_id_id(run, sel(c"runMode:beforeDate:"), string("kCFRunLoopDefaultMode"), soon);
                objc_autoreleasePoolPop(pool);
            }
        }
        true
    }

    /// Writes what the page looks like now over `rgba`, which has four bytes for each pixel, as in `Picture`. On an
    /// error `rgba` is as it was.
    pub fn draw(&mut self, rgba: &mut [u8]) -> Result<(), Error> {
        if rgba.len() != self.width * self.height * 4 || ENDED.get() {
            return Err(Error::NoPicture);
        }
        RUNS.set(RUNS.get() + 1); // an answer that comes after we gave up on it is not the next one's
        WANTED.set(Some((self.width, self.height)));
        TAKEN.set(None);
        take();
        let done = self.wait(&|| WANTED.get().is_none());
        WANTED.set(None);
        let picture = TAKEN.take().filter(|_| done).ok_or(Error::NoPicture)?;
        rgba.copy_from_slice(&picture.rgba);
        Ok(())
    }

    /// The mouse is at this point, from the top left; dragging while the button is down.
    pub fn move_to(&mut self, x: f64, y: f64) {
        const MOVED: usize = 5;
        const DRAGGED: usize = 6;
        if self.down {
            self.mouse(DRAGGED, c"mouseDragged:", x, y);
        } else {
            self.mouse(MOVED, c"mouseMoved:", x, y);
        }
    }

    /// The main button goes down at this point.
    pub fn press(&mut self, x: f64, y: f64) {
        const DOWN: usize = 1;
        self.down = true;
        self.mouse(DOWN, c"mouseDown:", x, y);
    }

    /// The main button comes up at this point.
    pub fn release(&mut self, x: f64, y: f64) {
        const UP: usize = 2;
        self.down = false;
        self.mouse(UP, c"mouseUp:", x, y);
    }

    fn mouse(&self, kind: usize, method: &CStr, x: f64, y: f64) {
        if x.is_nan() || y.is_nan() {
            return;
        }
        // Far outside is as good as further outside, and WebKit gets a number that it can round.
        let near = |at: f64| at.clamp(-(MAX_SIDE as f64), 2.0 * MAX_SIDE as f64);
        // AppKit counts from the bottom left.
        let at = Point { x: near(x), y: self.height as f64 - near(y) };
        let new = sel(
            c"mouseEventWithType:location:modifierFlags:timestamp:windowNumber:context:eventNumber:clickCount:pressure:",
        );
        // SAFETY: on the main thread, with the documented types; the view lives as long as `self`. An owner of a
        // tracking area that asks for moves has the method, because AppKit calls it there itself.
        unsafe {
            let pool = objc_autoreleasePoolPush();
            let number = send_for_int(self.window, sel(c"windowNumber"));
            let event = send_mouse(class(c"NSEvent"), new, kind, at, 0, now(), number, null_mut(), 0, 1, 1.0);
            let to = if method == c"mouseMoved:" { self.mover() } else { self.view };
            send_id(to, sel(method), event);
            objc_autoreleasePoolPop(pool);
        }
    }

    /// Who wants to know that the mouse moved: a view says so with a tracking area, whose owner need not be the view.
    ///
    /// # Safety
    /// Inside a pool, on the main thread.
    unsafe fn mover(&self) -> Id {
        const MOVES: isize = 2; // NSTrackingMouseMoved
        // SAFETY: by the contract; `at` stays under the length of the array.
        unsafe {
            let areas = send(self.view, sel(c"trackingAreas"));
            (0..send_for_int(areas, sel(c"count")))
                .map(|at| send_int(areas, sel(c"objectAtIndex:"), at))
                .find(|area| send_for_int(*area, sel(c"options")) & MOVES != 0)
                .map(|area| send(area, sel(c"owner")))
                .filter(|owner| !owner.is_null())
                .unwrap_or(self.view)
        }
    }

    /// A key goes down and up: `text` is what AppKit says it writes, `code` its place on the keyboard.
    pub fn key(&mut self, text: &str, code: u16) {
        // What AppKit sets for a key that has no character, such as an arrow.
        const FUNCTION: usize = 1 << 23;
        let flags = if text.chars().any(|key| ('\u{f700}'..='\u{f8ff}').contains(&key)) { FUNCTION } else { 0 };
        const DOWN: usize = 10;
        const UP: usize = 11;
        let new = sel(
            c"keyEventWithType:location:modifierFlags:timestamp:windowNumber:context:characters:charactersIgnoringModifiers:isARepeat:keyCode:",
        );
        let none = Point { x: 0.0, y: 0.0 };
        // SAFETY: as in `mouse`.
        unsafe {
            let pool = objc_autoreleasePoolPush();
            let (number, text) = (send_for_int(self.window, sel(c"windowNumber")), string(text));
            for (kind, method) in [(DOWN, c"keyDown:"), (UP, c"keyUp:")] {
                let event =
                    send_key(class(c"NSEvent"), new, kind, none, flags, now(), number, null_mut(), text, text, false, code);
                send_id(self.view, sel(method), event);
            }
            objc_autoreleasePoolPop(pool);
        }
    }
}

/// The time an event carries.
///
/// # Safety
/// After `begin`.
unsafe fn now() -> f64 {
    // SAFETY: `NSProcessInfo` is there once Foundation is, by the contract.
    unsafe { send_for_float(send(class(c"NSProcessInfo"), sel(c"processInfo")), sel(c"systemUptime")) }
}

impl Drop for Offscreen {
    fn drop(&mut self) {
        // WebKit is in the middle of a request then, and would go on with a view that is gone.
        assert!(SERVE.with(|serve| serve.try_borrow_mut().is_ok()), "an Offscreen was dropped by its own app");
        RUNS.set(RUNS.get() + 1); // nothing that is still on its way is for the next one
        VIEW.set(null_mut());
        WANTED.set(None);
        // SAFETY: on the main thread; the two objects are ours and not used again.
        unsafe {
            let pool = objc_autoreleasePoolPush();
            send_id(self.view, sel(c"setNavigationDelegate:"), null_mut());
            send(self.view, sel(c"stopLoading"));
            send(self.window, sel(c"close"));
            send(self.window, sel(c"release"));
            send(self.view, sel(c"release"));
            objc_autoreleasePoolPop(pool);
        }
        drop(SERVE.take());
        HOSTED.set(false);
        RUNNING.set(false);
    }
}

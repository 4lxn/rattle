# ui-desktop

A desktop window for a [`ui-state`](../ui-state/README.md) app ([#261](https://github.com/openrattleorg/rattle/issues/261)).
The app runs in the program itself as native code, with files, threads and sockets at hand, and the system's own web
view shows it. No browser is bundled, nothing is compiled to WebAssembly and no port is opened.

**macOS only for now.** On Windows and Linux the crate builds and `run` answers `Err(Error::Unsupported)`.

```rust
fn main() -> Result<(), ui_desktop::Error> {
    let window = Config::new("Counter").size(420.0, 240.0);
    ui_desktop::run::<Counter>(&window, || 0)
}
```

`Counter` is an ordinary app: the one in [examples/counter.rs](examples/counter.rs) would run in a browser through
[`ui-web`](../ui-web/README.md) with only its `main` changed. To run it:

```sh
STACK_OUT=/tmp/desktop stack/test.sh ui-desktop
cd /tmp/desktop && rustc --edition 2024 -L . --extern ui=libui.rlib --extern ui_state=libui_state.rlib \
  --extern ui_desktop=libui_desktop.rlib PATH/TO/stack/ui-desktop/examples/counter.rs && ./counter
```

| Setting | What |
|---|---|
| `Config::new(title)` | 800 by 600 points, resizable. The title is also the program's name in its menu |
| `size`, `min_size`, `resizable` | Of the page, without the title bar |
| `head(html)` | Styles, scripts and links for the page's `<head>`. Not escaped: never text from a user |
| `asset(path, type, bytes)` | A file the page loads at `path`, kept in the program with `include_bytes!`. Write spaces and accents as they are |
| `visible(false)` | Runs the page with no window on the screen, for a test |
| `quit()` | Closes the window from a handler; `run` returns |

## Pictures

`picture` takes an app and a state as `run` does, shows no window, and returns what the page looks like, for a test
that compares pixels or for a screenshot:

```rust
let picture = ui_desktop::picture::<Counter>(&window, || 3)?;
assert_eq!(picture.pixel(10, 10), Some([200, 40, 0, 255])); // red, green, blue, opacity
std::fs::write("counter.png", picture.png())?;
```

It is taken once the app has drawn itself and its `<img>` images and fonts are there, one pixel for each point of
`size`, in sRGB and in the light appearance. An image that only a style names is not waited for if the app added the
element. An image that never finishes loading is waited for without end; an app that can't start or quits first, or a
side over 16,384 points, is `Err(NoPicture)`. The system draws the text, so its exact pixels can differ
between two versions of macOS or two screens: compare boxes and colours, or allow a small difference. It pictures an
app's first state, so give it the state you want to see. It shows no scrollbars,
whatever the Mac's setting. It was only tried with a user logged in to the Mac's desktop.

## Inside another program

A program with a window and a loop of its own, such as a game, can show an app in its own picture: a menu, a tool
panel. `Offscreen` never opens a window. The host asks for a picture when it wants one, in memory that it owns, and
passes on the mouse and the keys that are meant for the app:

```rust
let mut panel = Offscreen::open::<Counter>(&Config::new("Counter").size(300.0, 200.0), || 0)?;
let mut pixels = vec![0; 300 * 200 * 4]; // the host's own, for its texture
// for each picture the host draws:
panel.move_to(mouse.x, mouse.y);
panel.click(20.0, 20.0);
panel.text("hello");
panel.key(Key::Enter);
panel.render(&mut pixels)?;
```

The page gets the same events as from a person, so focus, hover, typing and submitting work, and animations run. The
pixels are laid out as in `Picture`. The app only runs while the host is in `render` (or runs the main thread's run
loop), and input arrives in the order it was given, so what a click changes is in one of the next pictures. A small
panel took about a millisecond on the Mac it was tried on.

| Good to know | |
|---|---|
| `render` answers `Err(NoPicture)` and leaves the memory alone | It has another length, the app quit or can't start, or the page was silent for 10 seconds |
| `is_open()` is `false` once the app called `quit` | The host's own event loop goes on; drop the `Offscreen` |
| The host's menu, its delegate and its windows are left as they are | Its run loop does run inside `render`, so a timer of the host can fire there |
| The hidden window is in `NSApplication`'s list and says that it is visible | WebKit stops the animations of a page that is not. A host that goes through that list will meet it |
| The page is opaque and has one pixel for each point | No see-through panels and no Retina sharpness yet |
| Pixels go through memory | Copying them into a texture of the graphics card is the host's work |
| Not there yet | The wheel, the other mouse buttons, a double click, keys held with Shift or Command, a new size |
| In a drag the page reads `event.buttons` as 0 | macOS reports the real mouse there; `pointerdown` and `pointerup` are right |

## How it works

The page is drawn by `ui-web`'s own [`ui.js`](../ui-web/src/ui.js), so events, forms, focus, custom events, logs
(in the web view's console) and `ui_web::script` work as they do in a browser. In a browser `ui.js` calls the app's
WebAssembly exports; here [`desktop.js`](src/desktop.js) turns each call into a request for
`app://localhost/__app/...`, which the web view hands to this process. The requests are synchronous, so a handler can
still cancel a submit or a link, and a slow handler holds up the page, as it does in a browser.

| What it keeps | Why |
|---|---|
| Nothing listens on a port | No other program or site can talk to the app |
| The window opens only the program's own pages, in frames too | No site runs beside the app, where it could call it |
| A clicked `http`, `https` or `mailto` link opens in the user's own browser; every other scheme is refused | A page can't start other programs |
| A handler's cancel reaches the browser in time | A handled submit never leaves the page |
| Closing the window drops the app's state, and then `run` returns | Files and sockets it owns are closed |
| Reloading the page, or going back to it, starts the app again from its first state | As in a browser |
| The app runs for the page itself, never for a copy of it in a frame | The program holds one app, and the page around the frame is using it |
| A second `run` while the window is open answers `Err(AlreadyRunning)` and leaves the app alone | One window for now |

If the user quits the program instead (Command-Q, the Dock, logging out), macOS ends the process: the app's state is
dropped first, and `run` does not return. The Edit menu is there because macOS sends Command-C and the others
through it.

The calls to AppKit and WebKit are in [`foreign::webview`](../foreign/README.md); this crate has no `unsafe`. Both
frameworks, the Objective-C runtime and the declarations in that module are trusted. These are tests, not proofs.

## What it doesn't do yet

Windows and Linux; a texture of the graphics card as the target
([#346](https://github.com/openrattleorg/rattle/issues/346)); more than one window ([#347](https://github.com/openrattleorg/rattle/issues/347)); a tray icon or
your own menus ([#348](https://github.com/openrattleorg/rattle/issues/348)); shortcuts that work while another program
is in front ([#349](https://github.com/openrattleorg/rattle/issues/349)). A file input, `alert` and a link with
`target="_blank"` to one of the app's own pages do nothing. The app only changes in answer to an event: a thread can't
yet update the page by itself.

## Tests

```sh
stack/test.sh ui-desktop
stack/controls.py ui-desktop    # and foreign
python3 -B stack/ui-desktop/test.py          # macOS
```

The first tests every answer to the window without one, on any system. The last opens a real window (off the screen;
`--show` puts it on) with [examples/check.rs](examples/check.rs), where a script in the page clicks, types and submits,
runs a script of the app, loads assets, asks for a second window, puts itself in a frame, tries to leave for another
site, goes to another page and back, and then has the app quit. Then it takes pictures with
[examples/picture.rs](examples/picture.rs), one of them larger than most screens, and reads the files back with Python's
zlib and with macOS's own image reader. Last, [examples/offscreen.rs](examples/offscreen.rs) is a host program: it draws
an app into its own memory, moves over a button, clicks it, types in a field and reads the pixels. CI does not run it
yet.

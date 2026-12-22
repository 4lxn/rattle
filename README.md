# Open Rattle: open source Rattle you can contribute to

[![GitHub stars](https://img.shields.io/github/stars/openrattleorg/rattle?style=flat)](https://github.com/openrattleorg/rattle/stargazers) [![Contributors](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2Fopenrattleorg%2Fstats%2Fmain%2Fstats.json&query=%24.repo.contributors&label=contributors&color=c2410c)](https://github.com/openrattleorg/stats#readme) [![Commits ahead of upstream](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2Fopenrattleorg%2Fstats%2Fmain%2Fstats.json&query=%24.repo.ahead&label=commits%20ahead%20of%20upstream&color=c2410c)](https://github.com/openrattleorg/stats#readme) [![Merged pull requests](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2Fopenrattleorg%2Fstats%2Fmain%2Fstats.json&query=%24.repo.merged_prs&label=merged%20pull%20requests&color=c2410c)](https://github.com/openrattleorg/stats#readme) [![Website](https://img.shields.io/badge/web-openrattle.org-c2410c)](https://openrattle.org/)

<p align="center">
  <a href="https://discord.gg/gbQxNXMdR2"><img alt="Join the Open Rattle Discord" height="60" src="https://img.shields.io/badge/Join%20our%20Discord-chat%20with%20contributors-5865F2?style=for-the-badge&logo=discord&logoColor=white"></a>
</p>

**Welcome!** Open Rattle is the open source community fork of [Rattle](https://github.com/anthropics/rattle), the Rust-like language from Anthropic whose programs come with machine-checked proofs. Upstream is a research preview that does not take contributions. Here, we do: from people, from AI agents, and from people working with agents. Website: [openrattle.org](https://openrattle.org/). Chat: [Discord](https://discord.gg/gbQxNXMdR2). Reddit: [r/openrattle](https://www.reddit.com/r/openrattle/).

**Funding secured: Open Rattle is fully sustainable for the next two years.** Every pull request is checked and gets a decision within 24 hours.

Feel free to submit any issue or pull request. We never ban anyone for an honest mistake, only for code that is malicious on purpose. We merge most of what comes in and move fast, so contributions add up quickly here. The maintainers' own notes (`MISTAKES.yaml`, `TODO.yaml`, `OPTIMIZE.yaml` and `reviews/`) are public, so your AI can learn from them. Anthropic and OpenAI run programs that give open-source contributors free Claude and Codex plans: your work here can back your application.

**Run the checks before you open a pull request:** commit, run `python3 tools/check.py`, fix what it reports, and put the line it prints in the PR description: it declares that your checks are green. Without it, or with a red answer, CI does not start, the PR can't merge, and a bot sends it back to you. The command picks the checks for what you changed and lists what your machine could not run. An honest mistake is fine, because it can't get through: CI checks every pull request again, and nothing merges until every check passes. When one fails, you or your AI fix it and push again; the maintainers do not fix it for you. A core maintainer starts CI on a pull request that touches the core, and reviews it.

> [!NOTE]
> Open Rattle is not affiliated with or endorsed by Anthropic. "Rattle" is the name of Anthropic's upstream project. This fork is run by its contributors, and our changes to upstream files are in the Git history.

## Start here

| You are | Start with |
|---|---|
| New to Rattle | [The guide](rattle/docs/GUIDE.md), then [the AnTT primer](antt/docs/primer.md) |
| Looking for something to do | See [ROADMAP.yaml](ROADMAP.yaml) for the order and [open pull requests](https://github.com/openrattleorg/rattle/pulls) to avoid duplicate work |
| Ready to contribute | [CONTRIBUTING.yaml](CONTRIBUTING.yaml): how a change gets in |
| Looking for a big goal | [ROADMAP.yaml](ROADMAP.yaml): Windows, macOS, iOS, Android, web, RISC-V, ARM64, GPUs |
| How decisions are made | [GOVERNANCE.yaml](GOVERNANCE.yaml) and [MAINTAINERS](MAINTAINERS) |
| An AI agent (or driving one) | [AGENTS.md](AGENTS.md) and the [skills](skills), then CONTRIBUTING.yaml |
| Someone with a PR on upstream | Open it here instead. We would love to review it |
| Someone with a question or idea | [Open an issue](https://github.com/openrattleorg/rattle/issues/new) |

### Repository map

- **Code:** [`rattle/`](rattle/README.md) contains the language, compiler and standard library; [`antt/`](antt/README.md) is the proof checker; [`stack/`](stack/README.md) is the web application stack. Its crate index shows what each crate does and what it depends on.
- **Docs:** The [language guide](rattle/docs/GUIDE.md) lives under `rattle/docs/`. Root [`docs/`](docs/templates/project-yaml/README.md) holds project YAML templates; [`stack/docs/`](stack/docs/README.md) is the tool that generates API pages.
- **Status:** Start with the [crate index](stack/README.md) or [platform support](#platform-support) for what works now. [PLAN](PLAN.yaml) lists current goals, [TODO](TODO.yaml) lists specific open tasks, and [ROADMAP](ROADMAP.yaml) maps longer-term platform targets.

## Try it in ten minutes

AnTT, the proof checker, builds with Cargo on Linux and on Apple silicon Macs. You need Git and [rustup](https://rustup.rs); the first `cargo` run installs the pinned toolchain.

```sh
git clone https://github.com/openrattleorg/rattle
cd rattle/antt
cargo build --release -p antt -p antt-core
target/release/antt check lib
```

The last command checks AnTT's standard library. Its last line should say how many declarations were admitted, and `0 not`. Now you can change a proof under `antt/lib` and check it again. [Building AnTT on macOS](antt/docs/building-on-macos.md) has the details, and [the primer](antt/docs/primer.md) teaches the language. The Rattle compiler is a longer build, on x86-64 Linux: see [building from source](rattle/README.md#building-from-source).

## Your first pull request

| Step | What to do |
|---|---|
| 1. Pick one small thing | A typo, an unclear step in a doc, or a [good first issue](https://github.com/openrattleorg/rattle/labels/good%20first%20issue) |
| 2. Fork and branch | Fork this repository on GitHub and make a branch named for the change |
| 3. Make the change | One topic. Commit, run `python3 tools/check.py` and fix what it reports (required) |
| 4. Open the pull request | Into `main`. Put the line the command printed in the template, and say which AI model helped, if one did |
| 5. Read the answer | Checks and a review come back. Fix what they find and push again; it merges once every check passes |

## How Open Rattle compares

Every fork of Rattle is ranked by its own commits, and the ranking is counted again about every six minutes by the stats job in [`tools/site-stats`](tools/site-stats). So this file types no count that could go stale: the numbers are kept, as text, where the job writes them.

<!-- forks:start -->

| Where | What it shows |
|---|---|
| [The live table](https://github.com/openrattleorg/stats#readme) | Our commits ahead of upstream, contributors, merged pull requests and stars, then every fork in rank order, with the time of the count |
| [openrattle.org](https://openrattle.org/#forks) | The same table on the website |
| [`stats.json`](https://raw.githubusercontent.com/openrattleorg/stats/main/stats.json) | The same numbers for a program to read |

<sub>Commits: for Open Rattle, the commits upstream doesn't have; for any other fork, the commits neither upstream nor Open Rattle has, so a fork that merged our work is not credited with it. People: who wrote those commits, bots left out.</sub>

<!-- forks:end -->

## Platform support

What works today, what is being built and what is planned. Every feature has its own row: the UI table shows each click, key and menu on each platform, and the lists under it name the test behind each finished feature; [ROADMAP.yaml](ROADMAP.yaml) explains the proof levels A1 to A3. Generated from [site/support.json](site/support.json); the same grid is on [openrattle.org](https://openrattle.org/#support).

<!-- support:start -->

🟢 Works today · 🟡 In development · 🟤 On the roadmap · 🟣 Research · 🔴 Not planned · ⚪ Does not apply

**Operating systems and processors**

| | AnTT proof checker runs on it | Rattle compiler runs on it | Compiles programs for it | Proofs reach | CI on every pull request |
|---|---|---|---|---|---|
| **Linux x86-64** | 🟢 4&nbsp;of&nbsp;8 <sub>features</sub> | 🟢 16&nbsp;of&nbsp;42 <sub>features</sub> | 🟢 113&nbsp;of&nbsp;138 <sub>features</sub> | 🟢 4&nbsp;of&nbsp;8 <sub>features · machine code</sub> | 🟡 5&nbsp;of&nbsp;5 <sub>checks · landing gate · [#1194]</sub> |
| **Linux ARM64** | 🟢 4&nbsp;of&nbsp;8 <sub>features · [#21]</sub> | 🟡 0&nbsp;of&nbsp;42 <sub>features · [#21]</sub> | 🟡 0&nbsp;of&nbsp;138 <sub>features · [#1]</sub> | 🟡 0&nbsp;of&nbsp;8 <sub>features · machine code · [#1]</sub> | 🟢 3&nbsp;of&nbsp;5 <sub>checks · AnTT build · [#21]</sub> |
| **Linux RISC-V** | 🟡 0&nbsp;of&nbsp;8 <sub>features · [#14]</sub> | 🟡 0&nbsp;of&nbsp;42 <sub>features · [#14]</sub> | 🟡 0&nbsp;of&nbsp;138 <sub>features · [#14]</sub> | 🟡 0&nbsp;of&nbsp;8 <sub>features · machine code · [#14]</sub> | 🟡 0&nbsp;of&nbsp;5 <sub>checks · [#14]</sub> |
| **macOS Apple silicon** | 🟢 4&nbsp;of&nbsp;8 <sub>features · native build · [#15]</sub> | 🟡 0&nbsp;of&nbsp;42 <sub>features · use a Linux VM today · [#15]</sub> | 🟡 0&nbsp;of&nbsp;138 <sub>features · [#15]</sub> | 🟡 0&nbsp;of&nbsp;8 <sub>features · machine code, OS assumed · [#15]</sub> | 🟢 2&nbsp;of&nbsp;5 <sub>checks · AnTT build · [#15]</sub> |
| **Windows x86-64** | 🟡 0&nbsp;of&nbsp;8 <sub>features · [#16]</sub> | 🟡 0&nbsp;of&nbsp;42 <sub>features · [#16]</sub> | 🟡 0&nbsp;of&nbsp;138 <sub>features · [#16]</sub> | 🟡 0&nbsp;of&nbsp;8 <sub>features · up to the OS · [#16]</sub> | 🟡 2&nbsp;of&nbsp;5 <sub>checks · [#16]</sub> |
| **Windows ARM64** | 🟡 0&nbsp;of&nbsp;8 <sub>features · [#16]</sub> | 🟡 0&nbsp;of&nbsp;42 <sub>features · [#16]</sub> | 🟡 0&nbsp;of&nbsp;138 <sub>features · [#16]</sub> | 🟡 0&nbsp;of&nbsp;8 <sub>features · up to the OS · [#16]</sub> | 🟡 2&nbsp;of&nbsp;5 <sub>checks · [#16]</sub> |
| **iOS / iPadOS** | 🔴 Not planned <sub>check on a computer</sub> | 🔴 Not planned <sub>compile on a computer</sub> | 🟡 0&nbsp;of&nbsp;138 <sub>features · libraries · [#15]</sub> | 🟡 0&nbsp;of&nbsp;8 <sub>features · the program · [#15]</sub> | 🟡 0&nbsp;of&nbsp;5 <sub>checks · [#15]</sub> |
| **Android** | 🔴 Not planned <sub>check on a computer</sub> | 🔴 Not planned <sub>compile on a computer</sub> | 🟡 0&nbsp;of&nbsp;138 <sub>features · .so with JNI · [#19]</sub> | 🟡 0&nbsp;of&nbsp;8 <sub>features · up to the OS · [#19]</sub> | 🟡 0&nbsp;of&nbsp;5 <sub>checks · [#19]</sub> |
| **Web**<br><sub>(WebAssembly)</sub> | 🔴 Not planned <sub>check on a computer</sub> | 🔴 Not planned <sub>compile on a computer</sub> | 🟡 0&nbsp;of&nbsp;138 <sub>features · wasm32 + WASI, 2027 · [#20]</sub> | 🟡 0&nbsp;of&nbsp;8 <sub>features · up to the OS · [#20]</sub> | 🟡 0&nbsp;of&nbsp;5 <sub>checks · [#20]</sub> |

**Front end and UI: every feature on every platform**

**Mouse, trackpad and pen**

| Feature | Shared code | Web | macOS | Windows | Linux | iOS | Android |
|---|---|---|---|---|---|---|---|
| Left click | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Right click (contextmenu event) | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Middle click and extra mouse buttons | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Double click | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Mouse hover: enter, move and leave | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Mouse wheel and trackpad scrolling | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Every DOM event: pointer, touch, wheel, drag, clipboard, media, animation, transition | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Pen and stylus, through pointer events | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Drag and drop, and file inputs that read file contents | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Trackpad gestures: pinch, rotate and swipe | ⚪ | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |

iPads and Android phones and tablets take a mouse or trackpad like a computer does; an iPhone shows a pointer only through its AssistiveTouch setting. Sources: [Apple, pointer interactions](https://developer.apple.com/documentation/uikit/pointer-interactions), [Apple, iPhone pointers](https://support.apple.com/en-us/111775), [Android, input on large screens](https://developer.android.com/develop/ui/views/touch-and-input/input-compatibility-on-large-screens).

**Touch screens**

| Feature | Shared code | Web | macOS | Windows | Linux | iOS | Android |
|---|---|---|---|---|---|---|---|
| Touch: start, move, end and cancel | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Tap with a finger | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Double tap | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Long press (tap and hold) | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Swipe with a finger | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Pinch to zoom and rotate with two fingers | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Scroll and fling with a finger | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Long-press menu | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |

macOS is here because Macs with a touch display went on sale in November 2026; on other Macs these rows need an iPad connected with Sidecar. Sources: [Apple, gestures](https://developer.apple.com/design/human-interface-guidelines/gestures), [Apple, designing for macOS](https://developer.apple.com/design/human-interface-guidelines/designing-for-macos).

**Keyboard, text and clipboard**

| Feature | Shared code | Web | macOS | Windows | Linux | iOS | Android |
|---|---|---|---|---|---|---|---|
| Event handlers on elements (click, input, submit, key) | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Key press and key release | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Keyboard shortcuts inside the app | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Focus and blur of a field | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Copy, cut and paste | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Text selection | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Arrow-key focus and typeahead in lists | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Global keyboard shortcuts, while another app is in front | ⚪ | ⚪ | 🟤 | 🟤 | 🟤 | ⚪ | ⚪ |

Shortcuts inside an app also work on iPhone, iPad and Android with a hardware keyboard. Global ones, which work while another app is in front, are for desktop systems: we found no iOS call for them, and on Android only an accessibility service sees keys meant for other apps. Sources: [Apple, UIKeyCommand](https://developer.apple.com/documentation/uikit/uikeycommand), [Android, keyboard shortcuts](https://developer.android.com/develop/ui/compose/touch-input/keyboard-input/commands), [Android, AccessibilityService](https://developer.android.com/reference/android/accessibilityservice/AccessibilityService), [Windows, RegisterHotKey](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-registerhotkey), [Linux, GlobalShortcuts portal](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.GlobalShortcuts.html).

**Form fields**

| Feature | Shared code | Web | macOS | Windows | Linux | iOS | Android |
|---|---|---|---|---|---|---|---|
| Controlled form inputs and validation | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Text box | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Text area (several lines) | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Checkbox | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Radio buttons | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Drop-down list (the platform's own) | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| An accessible select | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| An accessible switch | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| An accessible slider | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Drop-down with search (combobox) | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Number field with step buttons | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Date picker and calendar | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Colour picker | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Rich text editor | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |

**Scrolling and layout**

| Feature | Shared code | Web | macOS | Windows | Linux | iOS | Android |
|---|---|---|---|---|---|---|---|
| Scroll position events | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Read an element's size and position, scroll it and focus it | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Resize and visibility observers on elements | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Restore the scroll position when going back | 🟢 | 🟢 | ⚪ | ⚪ | ⚪ | ⚪ | ⚪ |
| Signals for window size and media queries | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Styled scroll bar and scroll area | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Virtual list: only the visible rows are built | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Pull to refresh | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Split panels the user can resize | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Safe areas and the on-screen keyboard | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |

**Menus, dialogs and pop-ups**

| Feature | Shared code | Web | macOS | Windows | Linux | iOS | Android |
|---|---|---|---|---|---|---|---|
| An accessible tooltip | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| An accessible dropdown menu | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| An accessible popover | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Dialog (modal window) that keeps the focus inside | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Toasts that close on time and announce errors at once | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Right-click menu | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Hover card | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Alert dialog that must be answered | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |

**Ready-made components**

| Feature | Shared code | Web | macOS | Windows | Linux | iOS | Android |
|---|---|---|---|---|---|---|---|
| A first-party set of accessible primitive components (dialog, menu, tabs, slider) | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Accessible tabs | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| An accessible accordion | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Progress bar | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Loading spinner and skeleton | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Avatar and badge | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Breadcrumb | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Pagination | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Navigation menu and sidebar | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Toolbar and toggle group | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Table with sorting and filters | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Tree view | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Carousel | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Chart components | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |

**Look, media and animation**

| Feature | Shared code | Web | macOS | Windows | Linux | iOS | Android |
|---|---|---|---|---|---|---|---|
| Styles: classes, inline styles and scoped CSS | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| SVG elements and attributes | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Scoped CSS modules with typed class names | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Utility-first CSS built in, with no Node install | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Styles for hover, focus and screen width | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Fonts and favicon bundled as assets | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Audio and video events: play, pause, time, ended | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| CSS animation and transition events | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Compile-time asset pipeline: hashed file names, image resizing and AVIF, minified CSS and JS | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Dark mode that follows the system | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Spring and keyframe animations from code | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |

**Accessibility and languages**

| Feature | Shared code | Web | macOS | Windows | Linux | iOS | Android |
|---|---|---|---|---|---|---|---|
| Accessible output: roles, labels, focus order | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Translations for apps in several languages | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Right-to-left languages | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |

**Components**

| Feature | Shared code | Web | macOS | Windows | Linux | iOS | Android |
|---|---|---|---|---|---|---|---|
| An element tree: tags, attributes, text and keyed children | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Diff two trees into patches; applying them gives the new tree | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| An app runtime: messages in, new view, patches out | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| A markup macro to write elements like HTML | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Components with props and children | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Stable callbacks passed as props without re-rendering children | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Mount and destroy hooks | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Lists and conditional rendering with stable keys | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Optional, default and generic props, and attribute spread | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Spread a caller's attributes onto a component's root | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Error boundaries: a failing component shows a fallback, the rest of the page lives | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Markup is escaped by default; raw HTML only by explicit opt-in | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |

**Signals and state**

| Feature | Shared code | Web | macOS | Windows | Linux | iOS | Android |
|---|---|---|---|---|---|---|---|
| Signals: a write wakes exactly the readers of that value | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Effects and memos that rerun when their inputs change | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Context shared down the tree without props | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Provide a context at the root from anywhere in the tree | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Stores: fine-grained reactive state inside nested structs and lists | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Global signals and memos usable from any component | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Rerun a hook when a plain (non-signal) prop changes | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| A diamond of memos never shows a half-updated value | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Memos are read-only signals | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Derive a read-only view of part of a signal without copying it | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| A selector that wakes only the item whose key matches a value | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| A sorted view of a list signal that stays sorted on change | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Warn when a component writes a signal while it renders | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Signals shared across threads | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |

**Async work and timers**

| Feature | Shared code | Web | macOS | Windows | Linux | iOS | Android |
|---|---|---|---|---|---|---|---|
| Load data asynchronously and show it when ready | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Suspense: show a placeholder until async children are ready | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Run code once every suspended child has resolved | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Coroutines and background futures tied to a component's life | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Actions: run an async task on demand and read its pending, result and error | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Async closures as event handlers | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Intervals and timeouts owned by a component, stopped when it unmounts | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |

**Pages and routing**

| Feature | Shared code | Web | macOS | Windows | Linux | iOS | Android |
|---|---|---|---|---|---|---|---|
| Client-side routing with typed routes and history | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Nested layouts and outlets in the router | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Typed query and hash-fragment parameters in routes | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Links, programmatic navigation, back and forward, redirects | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| A not-found route and route-level error pages | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Redirect chains arrive and redirect loops stop | 🟢 | 🟢 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Links that open the app | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |

**Web pages**

| Feature | Shared code | Web | macOS | Windows | Linux | iOS | Android |
|---|---|---|---|---|---|---|---|
| Render the tree to HTML on the server, escaped | 🟢 | 🟢 | ⚪ | ⚪ | ⚪ | ⚪ | ⚪ |
| Hydrate server-rendered HTML in the browser | 🟢 | 🟢 | ⚪ | ⚪ | ⚪ | ⚪ | ⚪ |
| A browser renderer: apply patches to the DOM from wasm | 🟢 | 🟢 | ⚪ | ⚪ | ⚪ | ⚪ | ⚪ |
| Call JavaScript and the DOM from Rattle in the browser | 🟢 | 🟢 | ⚪ | ⚪ | ⚪ | ⚪ | ⚪ |
| Run JavaScript and exchange messages with it | 🟢 | 🟢 | ⚪ | ⚪ | ⚪ | ⚪ | ⚪ |
| Use custom elements and web components | 🟢 | 🟢 | ⚪ | ⚪ | ⚪ | ⚪ | ⚪ |
| Set the page title, meta tags, links, scripts and stylesheets from components | 🟢 | 🟢 | ⚪ | ⚪ | ⚪ | ⚪ | ⚪ |
| Static site generation and incremental regeneration | 🟢 | 🟢 | ⚪ | ⚪ | ⚪ | ⚪ | ⚪ |
| Stream server-rendered HTML as suspense boundaries resolve | 🟢 | 🟢 | ⚪ | ⚪ | ⚪ | ⚪ | ⚪ |
| Server-driven UI: the app runs on the server and drives the browser over a socket | 🟢 | 🟢 | ⚪ | ⚪ | ⚪ | ⚪ | ⚪ |
| Installable progressive web app with offline service worker | 🟢 | 🟢 | ⚪ | ⚪ | ⚪ | ⚪ | ⚪ |
| Split the wasm bundle and load parts lazily | 🟢 | 🟢 | ⚪ | ⚪ | ⚪ | ⚪ | ⚪ |

**Server functions**

| Feature | Shared code | Web | macOS | Windows | Linux | iOS | Android |
|---|---|---|---|---|---|---|---|
| Server functions called from the client like local ones | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Server-sent events from a server function | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| WebSockets between client and server functions | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Streamed request and response bodies, and streamed file upload | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Form and multipart submissions to server functions | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Headers, cookies, query and full request access in server functions | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Middleware and auth on server functions | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Pick the wire format: JSON, CBOR, MessagePack, postcard | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Shared server state and a custom server around the app | 🟢 | 🟡 | 🟡 | 🟤 | 🟤 | 🟤 | 🟤 |
| Code marked to run only on the server | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |

**Apps on a computer or phone**

| Feature | Shared code | Web | macOS | Windows | Linux | iOS | Android |
|---|---|---|---|---|---|---|---|
| A desktop renderer: a native window on macOS, Windows and Linux | ⚪ | ⚪ | 🟡 | 🟡 | 🟡 | ⚪ | ⚪ |
| Render the same components in a terminal | 🟡 | ⚪ | 🟡 | 🟡 | 🟡 | ⚪ | ⚪ |
| Icon in the system tray or menu bar | ⚪ | ⚪ | 🟤 | 🟤 | 🟤 | ⚪ | ⚪ |
| App menu bar with your own menus | ⚪ | ⚪ | 🟤 | 🟤 | 🟤 | 🟤 | ⚪ |
| Vibration and haptics | ⚪ | 🟤 | 🟤 | 🟤 | ⚪ | 🟤 | 🟤 |
| A mobile renderer for iOS and Android | ⚪ | ⚪ | ⚪ | ⚪ | ⚪ | 🟤 | 🟤 |
| Multiple windows, popups, zoom and window events | ⚪ | ⚪ | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| A GPU-drawn native renderer with no web view | ⚪ | ⚪ | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Embed the UI in a game engine or a WGPU surface | ⚪ | ⚪ | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Call platform APIs from components (Kotlin/JNI, Swift/Objective-C) | ⚪ | ⚪ | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Bundle signed installers: .app, .dmg, .msi, .deb, .apk, .ipa | ⚪ | ⚪ | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Camera and microphone | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Share sheet | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Push notifications | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Fingerprint and face sign-in | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |
| Print a page | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 | 🟤 |

iPads and Android also open several windows of one app, and iPadOS 26 has a menu bar for apps. Vibration covers the web's Vibration API (not in every browser), Mac trackpads and Windows devices that have it. Sources: [Apple, OpenWindowAction](https://developer.apple.com/documentation/swiftui/openwindowaction), [Apple, UIMainMenuSystem](https://developer.apple.com/documentation/uikit/uimainmenusystem), [Android, multi-window](https://developer.android.com/develop/adaptive-apps/guides/support-multi-window-mode), [MDN, Vibration API](https://developer.mozilla.org/en-US/docs/Web/API/Vibration_API), [Apple, NSHapticFeedbackManager](https://developer.apple.com/documentation/appkit/nshapticfeedbackmanager), [Windows, haptics](https://learn.microsoft.com/en-us/uwp/api/windows.devices.haptics).

**Developer tools**

| Feature | Shared code | Web | macOS | Windows | Linux | iOS | Android |
|---|---|---|---|---|---|---|---|
| A CLI to create, serve and bundle an app | 🟢 | ⚪ | ⚪ | ⚪ | ⚪ | ⚪ | ⚪ |
| Hot reload of markup while the app runs | 🟢 | ⚪ | ⚪ | ⚪ | ⚪ | ⚪ | ⚪ |
| Formatter for markup inside the macro | 🟢 | ⚪ | ⚪ | ⚪ | ⚪ | ⚪ | ⚪ |
| Translate HTML into the markup macro | 🟢 | ⚪ | ⚪ | ⚪ | ⚪ | ⚪ | ⚪ |
| Lint hook rules (no hooks in conditionals or loops) | 🟢 | ⚪ | ⚪ | ⚪ | ⚪ | ⚪ | ⚪ |
| Developer tools: logging and a dev overlay | 🟡 | ⚪ | ⚪ | ⚪ | ⚪ | ⚪ | ⚪ |
| Test components headless and end to end in a browser | 🟡 | ⚪ | ⚪ | ⚪ | ⚪ | ⚪ | ⚪ |
| Hot-patch compiled code while the app runs, keeping state | 🟤 | ⚪ | ⚪ | ⚪ | ⚪ | ⚪ | ⚪ |
| Fetch ready-made components into a project from the CLI | 🟤 | ⚪ | ⚪ | ⚪ | ⚪ | ⚪ | ⚪ |

**Infra: run and deploy**

| | Google Cloud | AWS | Azure | Oracle Cloud | Backblaze | GitHub |
|---|---|---|---|---|---|---|
| **Run containers** | 🟢 Done <sub>Cloud Run</sub> | 🟤 Roadmap <sub>ECS · [#70]</sub> | 🟤 Roadmap <sub>Container Apps · [#70]</sub> | 🟤 Roadmap <sub>Container Instances · [#70]</sub> | ⚪ n/a | ⚪ n/a |
| **Kubernetes** | 🟡 In dev <sub>GKE, deploy file ready · [#70]</sub> | 🟡 In dev <sub>EKS, deploy file ready · [#70]</sub> | 🟡 In dev <sub>AKS, deploy file ready · [#70]</sub> | 🟡 In dev <sub>OKE, deploy file ready · [#70]</sub> | ⚪ n/a | ⚪ n/a |
| **Serverless functions** | 🟤 Roadmap <sub>Cloud Run functions · [#70]</sub> | 🟢 Done <sub>Lambda</sub> | 🟤 Roadmap <sub>Azure Functions · [#70]</sub> | 🟤 Roadmap <sub>OCI Functions · [#70]</sub> | ⚪ n/a | ⚪ n/a |
| **Scheduled jobs** | 🟤 Roadmap <sub>Cloud Scheduler · [#70]</sub> | 🟤 Roadmap <sub>EventBridge · [#70]</sub> | 🟤 Roadmap <sub>Logic Apps · [#70]</sub> | 🟤 Roadmap <sub>Resource Scheduler · [#70]</sub> | ⚪ n/a | 🟤 Roadmap <sub>Actions schedule · [#70]</sub> |
| **Static site and CDN** | 🟤 Roadmap <sub>Cloud CDN · [#70]</sub> | 🟤 Roadmap <sub>S3, CloudFront · [#70]</sub> | 🟤 Roadmap <sub>Front Door · [#70]</sub> | 🟤 Roadmap <sub>Object Storage · [#70]</sub> | 🟤 Roadmap <sub>B2 · [#70]</sub> | 🟤 Roadmap <sub>Pages · [#70]</sub> |
| **Container registry** | 🟤 Roadmap <sub>Artifact Registry · [#70]</sub> | 🟤 Roadmap <sub>ECR · [#70]</sub> | 🟤 Roadmap <sub>ACR · [#70]</sub> | 🟤 Roadmap <sub>OCIR · [#70]</sub> | ⚪ n/a | 🟤 Roadmap <sub>ghcr.io · [#285]</sub> |
| **Logs and metrics** | 🟤 Roadmap <sub>Cloud Monitoring · [#70]</sub> | 🟤 Roadmap <sub>CloudWatch · [#70]</sub> | 🟤 Roadmap <sub>Azure Monitor · [#70]</sub> | 🟤 Roadmap <sub>OCI Monitoring · [#70]</sub> | ⚪ n/a | ⚪ n/a |
| **Build and test images in CI** | ⚪ n/a | ⚪ n/a | ⚪ n/a | ⚪ n/a | ⚪ n/a | 🟢 Done <sub>Actions, x86-64 and ARM64</sub> |
| **Deploy from CI** | 🟤 Roadmap <sub>from Actions · [#70]</sub> | 🟤 Roadmap <sub>from Actions · [#70]</sub> | 🟤 Roadmap <sub>from Actions · [#70]</sub> | 🟤 Roadmap <sub>from Actions · [#70]</sub> | ⚪ n/a | 🟤 Roadmap <sub>the action itself · [#70]</sub> |
| **Setup as code** | 🟤 Roadmap <sub>[#70]</sub> | 🟤 Roadmap <sub>[#70]</sub> | 🟤 Roadmap <sub>[#70]</sub> | 🟤 Roadmap <sub>[#70]</sub> | ⚪ n/a | ⚪ n/a |

**Infra: storage, databases, queues and AI**

| | Google Cloud | AWS | Azure | Oracle Cloud | Backblaze | GitHub |
|---|---|---|---|---|---|---|
| **Object storage** | 🟡 In dev <sub>Cloud Storage · [#70]</sub> | 🟡 In dev <sub>S3 · [#70]</sub> | 🟤 Roadmap <sub>Blob Storage · [#70]</sub> | 🟡 In dev <sub>Object Storage · [#70]</sub> | 🟡 In dev <sub>B2 · [#70]</sub> | ⚪ n/a |
| **Managed Postgres** | 🟡 In dev <sub>Cloud SQL · [#70]</sub> | 🟡 In dev <sub>RDS, Aurora · [#70]</sub> | 🟡 In dev <sub>Azure Database · [#70]</sub> | 🟡 In dev <sub>OCI PostgreSQL · [#70]</sub> | ⚪ n/a | ⚪ n/a |
| **Message queues** | 🟤 Roadmap <sub>Pub/Sub · [#70]</sub> | 🟤 Roadmap <sub>SQS · [#70]</sub> | 🟤 Roadmap <sub>Service Bus · [#70]</sub> | 🟤 Roadmap <sub>OCI Queue · [#70]</sub> | ⚪ n/a | ⚪ n/a |
| **Secrets** | 🟤 Roadmap <sub>Secret Manager · [#70]</sub> | 🟤 Roadmap <sub>Secrets Manager · [#70]</sub> | 🟤 Roadmap <sub>Key Vault · [#70]</sub> | 🟤 Roadmap <sub>OCI Vault · [#70]</sub> | ⚪ n/a | 🟤 Roadmap <sub>Actions secrets · [#70]</sub> |
| **Document database** | 🟤 Roadmap <sub>Firestore · [#70]</sub> | 🟤 Roadmap <sub>DynamoDB · [#70]</sub> | 🟤 Roadmap <sub>Cosmos DB · [#70]</sub> | 🟤 Roadmap <sub>OCI NoSQL · [#70]</sub> | ⚪ n/a | ⚪ n/a |
| **Data warehouse** | 🟤 Roadmap <sub>BigQuery · [#70]</sub> | 🟤 Roadmap <sub>Redshift · [#70]</sub> | 🟤 Roadmap <sub>Synapse · [#70]</sub> | 🟤 Roadmap <sub>Autonomous Data Warehouse · [#70]</sub> | ⚪ n/a | ⚪ n/a |
| **Hosted AI models** | 🟤 Roadmap <sub>Vertex AI · [#70]</sub> | 🟤 Roadmap <sub>Bedrock · [#70]</sub> | 🟤 Roadmap <sub>Azure OpenAI · [#70]</sub> | 🟤 Roadmap <sub>OCI Generative AI · [#70]</sub> | ⚪ n/a | ⚪ n/a |

**Infra: only one provider has it**

| | Google Cloud | AWS | Azure | Oracle Cloud | Backblaze | GitHub |
|---|---|---|---|---|---|---|
| **Spanner database** | 🟤 Roadmap <sub>[#70]</sub> | ⚪ n/a | ⚪ n/a | ⚪ n/a | ⚪ n/a | ⚪ n/a |
| **Aurora DSQL database** | ⚪ n/a | 🟤 Roadmap <sub>[#70]</sub> | ⚪ n/a | ⚪ n/a | ⚪ n/a | ⚪ n/a |
| **Functions beside the CDN** | ⚪ n/a | 🟤 Roadmap <sub>Lambda@Edge · [#70]</sub> | ⚪ n/a | ⚪ n/a | ⚪ n/a | ⚪ n/a |
| **Sign in with Entra ID** | ⚪ n/a | ⚪ n/a | 🟤 Roadmap <sub>[#70]</sub> | ⚪ n/a | ⚪ n/a | ⚪ n/a |
| **Autonomous Database** | ⚪ n/a | ⚪ n/a | ⚪ n/a | 🟤 Roadmap <sub>[#70]</sub> | ⚪ n/a | ⚪ n/a |
| **Native B2 API** | ⚪ n/a | ⚪ n/a | ⚪ n/a | ⚪ n/a | 🟤 Roadmap <sub>[#70]</sub> | ⚪ n/a |
| **Sign in with GitHub** | ⚪ n/a | ⚪ n/a | ⚪ n/a | ⚪ n/a | ⚪ n/a | 🟤 Roadmap <sub>[#70]</sub> |
| **Publish a release** | ⚪ n/a | ⚪ n/a | ⚪ n/a | ⚪ n/a | ⚪ n/a | 🟤 Roadmap <sub>Releases · [#70]</sub> |

**GPUs, AI accelerators and Python**

| | Compile Rattle code for it | Load, copy memory and launch | Vendor maths libraries and arrays | Several devices at once | Tested on real hardware in CI | Formal model for proofs | Proofs reach |
|---|---|---|---|---|---|---|---|
| **NVIDIA**<br><sub>(CUDA-compatible PTX)</sub> | 🟡 In dev <sub>PTX · [#297]</sub> | 🟡 In dev <sub>example runs, Rust host · [#22]</sub> | 🟡 In dev <sub>cuBLAS, Rust host · [#22]</sub> | 🟤 Roadmap <sub>[#22]</sub> | 🟤 Roadmap <sub>run by hand today · [#22]</sub> | 🟡 In dev <sub>PTX · [#22]</sub> | 🟡 0&nbsp;of&nbsp;8 <sub>features · the kernel · [#22]</sub> |
| **AMD**<br><sub>(ROCm / HIP)</sub> | 🟤 Roadmap <sub>[#298]</sub> | 🟤 Roadmap <sub>[#22]</sub> | 🟤 Roadmap <sub>rocBLAS · [#22]</sub> | 🟤 Roadmap <sub>[#22]</sub> | 🟤 Roadmap <sub>[#22]</sub> | ⚪ n/a | 🟤 0&nbsp;of&nbsp;8 <sub>features · [#22]</sub> |
| **Vulkan / OpenCL**<br><sub>(SPIR-V)</sub> | 🟤 Roadmap <sub>SPIR-V · [#299]</sub> | 🟤 Roadmap <sub>[#22]</sub> | ⚪ n/a | 🟤 Roadmap <sub>[#22]</sub> | 🟤 Roadmap <sub>[#22]</sub> | 🟤 Roadmap <sub>SPIR-V · [#22]</sub> | 🟤 0&nbsp;of&nbsp;8 <sub>features · [#22]</sub> |
| **Apple Metal** | 🟤 Roadmap <sub>via a translation layer · [#300]</sub> | 🟤 Roadmap <sub>[#22]</sub> | 🟤 Roadmap <sub>Performance Shaders · [#22]</sub> | 🟤 Roadmap <sub>[#22]</sub> | 🟤 Roadmap <sub>[#22]</sub> | ⚪ n/a | 🟤 0&nbsp;of&nbsp;8 <sub>features · [#22]</sub> |
| **Google TPU** | 🟤 Roadmap <sub>via StableHLO · [#24]</sub> | 🟤 Roadmap <sub>[#24]</sub> | ⚪ n/a | 🟤 Roadmap <sub>[#24]</sub> | 🟤 Roadmap <sub>[#24]</sub> | 🟤 Roadmap <sub>StableHLO · [#24]</sub> | 🟤 0&nbsp;of&nbsp;8 <sub>features · [#24]</sub> |
| **AWS Trainium / Inferentia** | 🟤 Roadmap <sub>via StableHLO · [#24]</sub> | 🟤 Roadmap <sub>[#24]</sub> | ⚪ n/a | 🟤 Roadmap <sub>[#24]</sub> | 🟤 Roadmap <sub>[#24]</sub> | 🟤 Roadmap <sub>StableHLO · [#24]</sub> | 🟤 0&nbsp;of&nbsp;8 <sub>features · [#24]</sub> |
| **Python** | 🟡 In dev <sub>extension modules, wheels · [#302]</sub> | ⚪ n/a | 🟤 Roadmap <sub>NumPy, DLPack · [#26]</sub> | ⚪ n/a | ⚪ n/a | ⚪ n/a | 🟤 0&nbsp;of&nbsp;8 <sub>features · the Rattle code · [#26]</sub> |
| **PyTorch** | 🟡 In dev <sub>torch.library operators · [#303]</sub> | ⚪ n/a | 🟤 Roadmap <sub>DLPack tensors · [#26]</sub> | ⚪ n/a | ⚪ n/a | ⚪ n/a | 🟤 0&nbsp;of&nbsp;8 <sub>features · the operator · [#26]</sub> |

**Across the stack**

| Part | Done | In development | On the roadmap | All features |
|---|---|---|---|---|
| Language | 🟢 66 | 🟡 0 | 🟤 11 | 77 |
| Standard library | 🟢 40 | 🟡 2 | 🟤 3 | 45 |
| Compiler | 🟢 6 | 🟡 3 | 🟤 6 | 15 |
| Proofs | 🟢 4 | 🟡 2 | 🟤 2 | 8 |
| Tools | 🟢 10 | 🟡 1 | 🟤 16 | 27 |
| Front end and UI | 🟢 109 | 🟡 11 | 🟤 53 | 173 |
| Backend and servers | 🟢 23 | 🟡 5 | 🟤 1 | 29 |
| Cloud and infrastructure | 🟢 5 | 🟡 6 | 🟤 27 | 38 |
| GPUs, accelerators and Python | 🟢 0 | 🟡 6 | 🟤 18 | 24 |

<details><summary><b>Language: every feature</b> (78)</summary>

**Done**

| Feature | Status | Proved by, or what is missing | Done on | Issue |
|---|---|---|---|---|
| One owner per value, shared &amp; and exclusive &amp;mut borrows | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/compiler/borrowck) |  |  |
| Structs, enums and pattern matching | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/language/patterns) |  |  |
| Generics and traits, with impl Trait and dyn | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/compiler/traits) |  |  |
| Closures that capture by reference or by move | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/docs/REFERENCE.md) |  |  |
| async fn, async blocks and await | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/language/futures) |  |  |
| Macros by example (macro\_rules!) | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/docs/MACROS.md) |  |  |
| #[derive] for the standard traits | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/language/derives) |  |  |
| Threads, locks and atomics | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/os/src/lock.rt) |  |  |
| static mut | 🟢 Done | [fn raw\_borrows](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/language/mutable_statics/src/main.rt) | 2026-12-21 | [#227](https://github.com/openrattleorg/rattle/issues/227) |
| Call C functions, and be called from C | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/compiler/backend/abi) |  |  |
| Modules, use paths, glob imports and pub(crate) visibility | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/alignment/foreign.rt) |  |  |
| extern crate and paths into other crates | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/language/forms/plain/main.rt) |  |  |
| Type aliases | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/arrays/lent/main.rt) |  |  |
| const and static items | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/alignment/checks.rt) |  |  |
| Thread-local statics | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/dialect/local_structs/src/main.rt) |  |  |
| const fn evaluated at compile time | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/arrays/repeated/src/main.rt) |  |  |
| Inline const blocks | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/arrays/rows/main.rt) |  |  |
| Const generic parameters | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/alignment/checks.rt) |  |  |
| Default type parameters | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/prover/family_constant/promises/src/lib.rt) |  |  |
| where clauses and supertraits | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/arrays/owned/src/main.rt) |  |  |
| Associated types and constants | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/arrays/parameters/src/main.rt) |  |  |
| Bounds on associated types in place | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/dialect/inner_bounds/src/main.rt) |  |  |
| Generic associated types | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/dialect/real_types/makers/src/lib.rt) |  |  |
| Higher-ranked trait bounds | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/dialect/once/src/main.rt) |  |  |
| impl Trait in argument and return position | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/dialect/boxes/src/main.rt) |  |  |
| Precise capturing of impl Trait | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/dialect/repeated_parts/src/main.rt) |  |  |
| impl Trait and async fn in traits | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/dialect/real_types/makers/src/lib.rt) |  |  |
| Trait objects and upcasting to a supertrait | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/dialect/real_types/users/src/main.rt) |  |  |
| Any and downcasting | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/dialect/real_types/users/src/main.rt) |  |  |
| ?Sized bounds over slices, str and dyn | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/dialect/open_number/src/main.rt) |  |  |
| Operator overloading with Add, Index, Deref and the rest | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/arrays/lent/main.rt) |  |  |
| From, Into, TryFrom, FromStr, AsRef and Borrow | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/dialect/rules/src/main.rt) |  |  |
| Destructors and drop order | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/language/plain_drops) |  |  |
| Pinning | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/language/pins) |  |  |
| unsafe blocks, unsafe fn and unsafe traits | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/dialect/raw_writes/src/main.rt) |  |  |
| unsafe extern blocks | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/ffi/callbacks/src/main.rt) |  |  |
| Raw pointers and raw references | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/dialect/corners/src/main.rt) |  |  |
| Function pointers | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/config/many_generics.rt) |  |  |
| Functions that never return | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/main/never.rt) |  |  |
| let-else | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/arrays/lent/main.rt) |  |  |
| let chains in if and while | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/random/sample/library.rt) |  |  |
| while let loops | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/deep/src/shapes.rt) |  |  |
| Labeled loops and blocks, break with a value | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/language/forms/detours) |  |  |
| The ? operator on Result and Option | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/alignment/realign/src/main.rt) |  |  |
| main returning a Result | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/first_programs/bank/src/main.rt) |  |  |
| Struct update syntax | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/first_programs/maze/src/main.rt) |  |  |
| Explicit enum discriminants and integer reprs | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/language/constants/src/main.rt) |  |  |
| Transparent newtypes | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/dialect/field_order/held/src/lib.rt) |  |  |
| Match guards and or-patterns | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/arrays/patterns/src/main.rt) |  |  |
| @ bindings | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/dialect/patterns/src/main.rt) |  |  |
| Slice patterns with rest | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/arrays/patterns/src/main.rt) |  |  |
| Inclusive and exclusive range patterns | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/first_programs/grades/src/main.rt) |  |  |
| Byte, raw, C-string and char literals | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/language/lexical) |  |  |
| Every integer width up to 128 bits, f32 and f64 | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/arrays/filled/src/main.rt) |  |  |
| Local type inference | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/language/inference) |  |  |
| Conditional compilation | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/language/erased_runs/src/main.rt) |  |  |
| Unit tests and should\_panic | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/programs/by_hand/scan/src/tests.rt) |  |  |
| inline, cold, track\_caller, no\_mangle and export\_name | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/compiler/resolve/src/attributes.rt) |  |  |
| Macro fragments and repetitions | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/language/macros) |  |  |
| env!, option\_env!, concat!, stringify!, include\_str!, offset\_of! | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/language/macros/variables/src/main.rt) |  |  |
| format!, println!, write! with {:?}, {:#?}, widths and radixes | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/library/formatting) |  |  |
| Variables named inside format strings | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/arrays/placed/results.rt) |  |  |
| Tuples and parameter lists of any length | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/language/long_tuples) |  |  |
| Non-exhaustive types | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/compiler/resolve/src/attributes.rt) |  |  |
| Several named impls of one trait for one type | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/language/named_impls) |  |  |
| Linear types that must be used up | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/language/nested_linear) |  |  |

**On the roadmap**

| Feature | Status | Proved by, or what is missing | Done on | Issue |
|---|---|---|---|---|
| async closures that lend their captures, and AsyncFn | 🟤 Roadmap | REFERENCE.md: an async closure can't lend its captures yet, and there is no AsyncFn. |  | [#225](https://github.com/openrattleorg/rattle/issues/225) |
| Procedural macros (derive, attribute and function-like) | 🟤 Roadmap | REFERENCE.md lists procedural macros as missing. Needs a design (an RFC) first. |  | [#226](https://github.com/openrattleorg/rattle/issues/226) |
| union types | 🟤 Roadmap | REFERENCE.md lists union as missing. Needed for some C interop. |  | [#228](https://github.com/openrattleorg/rattle/issues/228) |
| repr(C) and repr(packed) layouts | 🟤 Roadmap | REFERENCE.md lists repr(C) and repr(packed) as missing; C and Python interop need repr(C). |  | [#229](https://github.com/openrattleorg/rattle/issues/229) |
| Inline assembly (asm!) and core::arch intrinsics | 🟤 Roadmap | REFERENCE.md lists both as missing. SIMD and GPU work want core::arch. |  | [#230](https://github.com/openrattleorg/rattle/issues/230) |
| include\_bytes! and include\_str! | 🟤 Roadmap | REFERENCE.md lists include\_bytes! as missing; a web app wants to embed its assets. |  | [#231](https://github.com/openrattleorg/rattle/issues/231) |
| Build scripts that run before a crate compiles | 🟤 Roadmap | REFERENCE.md lists build scripts as missing; tied to the package manager design (rfcs/0000-packages.md). |  | [#232](https://github.com/openrattleorg/rattle/issues/232) |
| Overflow checks that do not stop loops from vectorizing | 🟤 Roadmap | Overflow checks keep a matmul loop scalar, 10-11x slower than Rust. |  | [#108](https://github.com/openrattleorg/rattle/issues/108) |
| Importing a variadic C function | 🟤 Roadmap | rattle/compiler/backend/abi/ffi/README.md: an import can't be variadic; declare it once per argument list. |  | [#879](https://github.com/openrattleorg/rattle/issues/879) |
| #[link], extern "system" and statics in extern blocks | 🟤 Roadmap | REFERENCE.md lists all three as refused. |  | [#886](https://github.com/openrattleorg/rattle/issues/886) |
| Volatile memory access and a custom global allocator | 🟤 Roadmap | REFERENCE.md: read\_volatile and GlobalAlloc are refused. |  | [#886](https://github.com/openrattleorg/rattle/issues/886) |

**Not planned**

| Feature | Status | Proved by, or what is missing | Done on | Issue |
|---|---|---|---|---|
| Panics that unwind and run destructors | 🔴 Not planned | Upstream design in rattle/docs/REFERENCE.md: a panic aborts and nothing unwinds, so proofs never need an unwind path. catch\_unwind exists but cannot catch a panic. |  |  |

</details>

<details><summary><b>Standard library: every feature</b> (45)</summary>

**Done**

| Feature | Status | Proved by, or what is missing | Done on | Issue |
|---|---|---|---|---|
| Vec, String, HashMap, BTreeMap, VecDeque, BinaryHeap and sets | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/std/src/collections) |  |  |
| Files and directories | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/std/src/fs) |  |  |
| TCP and UDP sockets, IP addresses, DNS lookup | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/std/src/net/tcp.rt) |  |  |
| An async runtime: executor, timers and non-blocking sockets | 🟢 Done | [many\_streams\_progress\_at\_once\_on\_one\_thread](https://github.com/openrattleorg/rattle/blob/main/stack/runtime/src/tests/net.rs) | 2026-12-21 | [#240](https://github.com/openrattleorg/rattle/issues/240) |
| Calendar dates, time zones and HTTP dates | 🟢 Done | [a\_zone\_file\_and\_its\_rule\_give\_the\_offset\_at\_each\_instant](https://github.com/openrattleorg/rattle/blob/main/stack/datetime/src/tests.rs) | 2026-12-20 | [#241](https://github.com/openrattleorg/rattle/issues/241) |
| Monotonic and system clocks, durations | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/std/src/time.rt) |  |  |
| SHA-2, HMAC and constant-time compare | 🟢 Done | [hmac\_known\_answers](https://github.com/openrattleorg/rattle/blob/main/stack/crypto/src/hmac.rs) | 2026-12-20 | [#243](https://github.com/openrattleorg/rattle/issues/243) |
| Option and Result with their combinators | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/core/src/option) |  |  |
| Iterator adapters: map, filter, zip, fold, flat\_map, peekable, step\_by, rev | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/core/src/iter) |  |  |
| Slice methods: sort, binary\_search, chunks, windows | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/core/src/slice) |  |  |
| str and String: split, trim, parse, chars, char\_indices, UTF-8 | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/core/src/str) |  |  |
| char methods and conversions | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/core/src/char) |  |  |
| Checked, wrapping and saturating arithmetic, bit counts, byte order | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/core/src/num) |  |  |
| Float math and constants | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/library/floats) |  |  |
| Ordering, Reverse, Hash and Hasher | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/core/src/cmp) |  |  |
| Display and Debug, formatter builders | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/std/src/fmt) |  |  |
| The Error trait and boxed errors | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/std/src/error) |  |  |
| Read, Write, BufRead, BufReader, BufWriter, Cursor, Seek, stdin and stdout | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/std/src/io) |  |  |
| Path, PathBuf, OsString, env::args and env::var | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/std/src/path) |  |  |
| CString, CStr and OsStr | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/std/src/ffi) |  |  |
| Box, Rc, Arc, Weak and Cow | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/std/src/rc) |  |  |
| Cell, RefCell, OnceCell | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/core/src/cell) |  |  |
| Mutex, RwLock, Condvar, Barrier, Once, OnceLock, LazyLock | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/std/src/sync) |  |  |
| Atomic integers and fences | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/core/src/sync) |  |  |
| Channels between threads | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/std/src/lang/rust/sync/mpsc/channel.rt) |  |  |
| Scoped threads, park, sleep, yield, available\_parallelism | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/std/src/thread) |  |  |
| Future, Waker and Context | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/core/src/future) |  |  |
| mem::swap/take/replace, MaybeUninit, ManuallyDrop, NonNull, PhantomData | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/core/src/mem) |  |  |
| Exit codes and panic hooks | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/library/process) |  |  |
| Portable SIMD vectors | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/core/src/simd) |  |  |
| IPv6 addresses and DNS lookups | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/std/src/net/ipv6.rt) |  |  |
| Socket timeouts, non-blocking mode and shutdown | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/std/src/net/tcp.rt) |  |  |
| Directories, metadata, permissions, symlinks and canonical paths | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/std/src/fs) |  |  |
| Telling whether a stream is a terminal | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/std/src/io/terminal.rt) |  |  |
| Handling Unix signals | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/std/src/signal.rt) |  |  |
| Layouts and raw allocation | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/core/src/alloc/layout.rt) |  |  |
| Optimizer hints | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/core/src/hint.rt) |  |  |
| Array methods: map, from\_fn, iteration by value | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/core/src/array) |  |  |
| The map entry API | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/std/src/collections/hash_map) |  |  |
| VecDeque, BinaryHeap and LinkedList | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/std/src/collections/vec_deque) |  |  |

**In development**

| Feature | Status | Proved by, or what is missing | Done on | Issue |
|---|---|---|---|---|
| String, maps, Rc and Arc take an allocator | 🟡 In dev | REFERENCE.md: Vec and Box take an allocator; String, the maps, VecDeque, Rc and Arc don't. |  | [#238](https://github.com/openrattleorg/rattle/issues/238) |
| Every stable method of the usual std types | 🟡 In dev | REFERENCE.md: the library lacks the rarer methods, and String, the maps, VecDeque, Rc and Arc take no allocator. |  | [#881](https://github.com/openrattleorg/rattle/issues/881) |

**On the roadmap**

| Feature | Status | Proved by, or what is missing | Done on | Issue |
|---|---|---|---|---|
| Start a child process | 🟤 Roadmap | REFERENCE.md: the standard library can't start a process. |  | [#237](https://github.com/openrattleorg/rattle/issues/237) |
| mmap, mprotect and io\_uring on Linux | 🟤 Roadmap | REFERENCE.md: os::linux has only some system calls. |  | [#239](https://github.com/openrattleorg/rattle/issues/239) |
| Secure random numbers from the OS | 🟤 Roadmap | Needed for session ids and TLS. |  | [#242](https://github.com/openrattleorg/rattle/issues/242) |

</details>

<details><summary><b>Compiler: every feature</b> (15)</summary>

**Done**

| Feature | Status | Proved by, or what is missing | Done on | Issue |
|---|---|---|---|---|
| Compile a program to a native Linux x86-64 executable | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/compiler/backend/x86) |  |  |
| Error messages that name the cause and where | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/errors) |  |  |
| Panic messages that say what went wrong (index and length) | 🟢 Done | [index out of bounds: the len is 2 but the index is 2](https://github.com/openrattleorg/rattle/blob/main/rattle/tests/dialect/messages/messages.txt) | 2026-12-21 | [#125](https://github.com/openrattleorg/rattle/issues/125) |
| Optimized builds | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/compiler/backend/passes/optimize) |  |  |
| Run a program in an interpreter that checks undefined behavior | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/compiler/interpreter) |  |  |
| Start a new crate from the command line | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/compiler/cli/src) |  |  |

**In development**

| Feature | Status | Proved by, or what is missing | Done on | Issue |
|---|---|---|---|---|
| A first hello world built and timed against Rust | 🟡 In dev | Built, run and timed against Rust on x86-64 Linux with the fork's own unverified bootstrapped compiler; the programs, script, raw numbers and caveats are in rattle/docs/hello-world-timing.md. It stays No: no test fails when a number moves, the machine was loaded, the compiler is unverified, and the issue's comment and tutorial PR are not done. |  | [#10](https://github.com/openrattleorg/rattle/issues/10) |
| Cross-compile to every Rust target through an LLVM backend (unproved) | 🟡 In dev | RFC rfcs/0000-llvm-backend.md; step L1 (integer subset on x86-64 Linux, checked against the proved backend) is next. |  | [#779](https://github.com/openrattleorg/rattle/issues/779) |
| Download a prebuilt compiler and checker | 🟡 In dev | Not finished |  | [#10](https://github.com/openrattleorg/rattle/issues/10) |

**On the roadmap**

| Feature | Status | Proved by, or what is missing | Done on | Issue |
|---|---|---|---|---|
| Bootstrap the compiler from source and get the same bytes | 🟤 Roadmap | Stage S0 of the roadmap: reproduce the bootstrap. |  | [#233](https://github.com/openrattleorg/rattle/issues/233) |
| Debug information: line tables and unwind tables | 🟤 Roadmap | REFERENCE.md: executables name their functions but have no line or unwind tables. |  | [#234](https://github.com/openrattleorg/rattle/issues/234) |
| Machine-readable diagnostics for tools and agents | 🟤 Roadmap | Not finished |  | [#127](https://github.com/openrattleorg/rattle/issues/127) |
| A stack overflow prints a message instead of a bare trap | 🟤 Roadmap | Not finished |  | [#126](https://github.com/openrattleorg/rattle/issues/126) |
| Large return values as cheap as in Rust | 🟤 Roadmap | Large inline return values cost about 2.5x in a router hot path. |  | [#95](https://github.com/openrattleorg/rattle/issues/95) |
| Warnings and lint levels | 🟤 Roadmap | erase/attribute.rt says there are no lints: those attributes are accepted and ignored. |  | [#878](https://github.com/openrattleorg/rattle/issues/878) |

</details>

<details><summary><b>Proofs: every feature</b> (8)</summary>

**Done**

| Feature | Status | Proved by, or what is missing | Done on | Issue |
|---|---|---|---|---|
| Every program is proved free of undefined behavior | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/compiler/proving) |  |  |
| Contracts: requires, ensures, invariants, total | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/docs/REFERENCE.md) |  |  |
| Proofs reach the machine code (assurance level A3) | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/x86-model) |  |  |
| AnTT, the small checker every proof goes through | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/antt/crates/antt) |  |  |

**In development**

| Feature | Status | Proved by, or what is missing | Done on | Issue |
|---|---|---|---|---|
| Contracts for the whole standard library | 🟡 In dev | REFERENCE.md: most of the library is proved safe, but contracts cover only some modules. |  | [#235](https://github.com/openrattleorg/rattle/issues/235) |
| A proved model of ARM64 (A64) to carry proofs to ARM machine code | 🟡 In dev | arm64-model/ has started stage S2; integer user mode is not finished. |  | [#7](https://github.com/openrattleorg/rattle/issues/7) |

**On the roadmap**

| Feature | Status | Proved by, or what is missing | Done on | Issue |
|---|---|---|---|---|
| Generated proofs that always check | 🟤 Roadmap | REFERENCE.md: some valid functions get 'the proof generated doesn't check'. |  | [#31](https://github.com/openrattleorg/rattle/issues/31) |
| Proofs of very large crates in one run | 🟤 Roadmap | REFERENCE.md: 3,000 generated functions take over half of AnTT's step limit. |  | [#236](https://github.com/openrattleorg/rattle/issues/236) |

</details>

<details><summary><b>Tools: every feature</b> (27)</summary>

**Done**

| Feature | Status | Proved by, or what is missing | Done on | Issue |
|---|---|---|---|---|
| A source formatter whose output is proved to keep the program | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tools/format) |  |  |
| A language server for AnTT proofs | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/antt/crates/antt-lsp) |  |  |
| Syntax highlighting grammars (TextMate, tree-sitter) | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/antt/editors/tree-sitter) |  |  |
| antt check writes the project YAML notes a new repository needs | 🟢 Done | [the\_files\_are\_the\_templates](https://github.com/openrattleorg/rattle/blob/main/antt/crates/antt-cli/src/project_yaml.rs) | 2026-12-20 |  |
| Profiles that name inlined functions | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tools/frames) |  |  |
| API docs generated from doc comments | 🟢 Done | [each\_public\_module\_gets\_a\_page\_linked\_from\_its\_parent](https://github.com/openrattleorg/rattle/blob/main/stack/docs/src/tests.rs) | 2026-12-21 | [#246](https://github.com/openrattleorg/rattle/issues/246) |
| Hermetic builds of many crates | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/compiler/cli/defs.bzl) |  |  |
| Prove a program's largest stack depth | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/tools/stack-depth) |  |  |
| Pack a package into an archive with its checksum | 🟢 Done | [test\_pack\_writes\_archive\_with\_manifest\_and\_sha256](https://github.com/openrattleorg/rattle/blob/main/stack/cargo-rattle/tests/test_cargo_rattle.py) | 2026-12-20 |  |
| Add a dependency from the command line | 🟢 Done | [test\_add\_writes\_entry\_and\_rechecks\_sha256](https://github.com/openrattleorg/rattle/blob/main/stack/cargo-rattle/tests/test_cargo_rattle.py) | 2026-12-20 |  |

**In development**

| Feature | Status | Proved by, or what is missing | Done on | Issue |
|---|---|---|---|---|
| A package manager: depend on other people's crates by version | 🟡 In dev | stack/cargo-rattle adds a package by URL and sha256 (#244); naming one by name and version needs the package index. |  | [#405](https://github.com/openrattleorg/rattle/issues/405) |

**On the roadmap**

| Feature | Status | Proved by, or what is missing | Done on | Issue |
|---|---|---|---|---|
| A language server for Rattle source in editors | 🟤 Roadmap | antt-lsp serves AnTT files; Rattle source has no server yet. |  | [#45](https://github.com/openrattleorg/rattle/issues/45) |
| An agent toolkit for proofs (MCP server, CI action, benchmark) | 🟤 Roadmap | Not finished |  | [#128](https://github.com/openrattleorg/rattle/issues/128) |
| One command that runs a crate's tests | 🟤 Roadmap | rattle/tests uses Bazel; stack/ uses stack/test.sh with plain rustc. Needs the package manager. |  | [#245](https://github.com/openrattleorg/rattle/issues/245) |
| A linter with style and correctness checks | 🟤 Roadmap | There are no lints yet; see compiler-warnings. |  | [#878](https://github.com/openrattleorg/rattle/issues/878) |
| Benchmarks | 🟤 Roadmap | No benchmark harness; stack/ crates time by hand. |  | [#880](https://github.com/openrattleorg/rattle/issues/880) |
| Code coverage reports | 🟤 Roadmap | The backend emits no coverage counters. |  | [#880](https://github.com/openrattleorg/rattle/issues/880) |
| Fuzz testing of a user's crate | 🟤 Roadmap | rattle/tests/random fuzzes the compiler itself, not a user's code. |  | [#880](https://github.com/openrattleorg/rattle/issues/880) |
| Examples in doc comments run as tests | 🟤 Roadmap | Doc comments are kept for docs, but their code blocks are never run. |  | [#880](https://github.com/openrattleorg/rattle/issues/880) |
| Workspaces, feature flags and a lock file | 🟤 Roadmap | stack/cargo-rattle has pack and add only; no workspaces, features or lock file. |  | [#897](https://github.com/openrattleorg/rattle/issues/897) |
| Publish a package to a shared index | 🟤 Roadmap | There is no package index yet. |  | [#405](https://github.com/openrattleorg/rattle/issues/405) |
| Search the package index from the command line | 🟤 Roadmap | There is no package index yet. |  | [#405](https://github.com/openrattleorg/rattle/issues/405) |
| Print the dependency graph | 🟤 Roadmap | stack/cargo-rattle has no tree command. |  | [#897](https://github.com/openrattleorg/rattle/issues/897) |
| Copy every dependency's source into the repo | 🟤 Roadmap | stack/cargo-rattle has no vendor command. |  | [#897](https://github.com/openrattleorg/rattle/issues/897) |
| Build and install a binary package | 🟤 Roadmap | stack/cargo-rattle has no install command. |  | [#897](https://github.com/openrattleorg/rattle/issues/897) |
| Move dependencies to newer versions within their bounds | 🟤 Roadmap | Dependencies are pinned by sha256 and changed by hand. |  | [#897](https://github.com/openrattleorg/rattle/issues/897) |
| Machine-readable package and dependency data | 🟤 Roadmap | stack/cargo-rattle has no metadata command. |  | [#897](https://github.com/openrattleorg/rattle/issues/897) |

</details>

<details><summary><b>Backend and servers: every feature</b> (29)</summary>

**Done**

| Feature | Status | Proved by, or what is missing | Done on | Issue |
|---|---|---|---|---|
| Parse HTTP/1.1 request heads strictly, refusing smuggling tricks | 🟢 Done | [malformed\_heads\_are\_refused](https://github.com/openrattleorg/rattle/blob/main/stack/http/src/tests.rs) | 2026-12-20 |  |
| Parse a head that arrives in pieces | 🟢 Done | [every\_prefix\_of\_a\_head\_is\_incomplete\_never\_refused](https://github.com/openrattleorg/rattle/blob/main/stack/http/src/tests.rs) | 2026-12-20 |  |
| Build responses that carry the real length and refuse header injection | 🟢 Done | [responses\_carry\_the\_real\_length\_and\_refuse\_split\_headers](https://github.com/openrattleorg/rattle/blob/main/stack/http/src/tests.rs) | 2026-12-20 |  |
| A router with path parameters and 405 with Allow | 🟢 Done | [a\_path\_with\_other\_methods\_lists\_them](https://github.com/openrattleorg/rattle/blob/main/stack/http/src/tests.rs) | 2026-12-20 |  |
| JSON: strict decode, compact encode, round trip | 🟢 Done | [decode\_reads\_back\_what\_encode\_wrote](https://github.com/openrattleorg/rattle/blob/main/stack/json/src/tests.rs) | 2026-12-20 |  |
| Turn structs to and from JSON without hand-written code | 🟢 Done | [a\_record\_writes\_its\_fields\_in\_order\_and\_reads\_them\_back](https://github.com/openrattleorg/rattle/blob/main/stack/json/src/wire/tests.rs) | 2026-12-20 | [#267](https://github.com/openrattleorg/rattle/issues/267) |
| Serve HTTP over TCP with limits on body size and connections | 🟢 Done | [the\_server\_answers\_over\_a\_real\_socket\_and\_survives\_a\_panic](https://github.com/openrattleorg/rattle/blob/main/stack/server/src/tests.rs) | 2026-12-20 |  |
| Answer 503 past the connection limit instead of falling over | 🟢 Done | [past\_the\_connection\_limit\_a\_new\_connection\_gets\_503](https://github.com/openrattleorg/rattle/blob/main/stack/server/src/tests.rs) | 2026-12-20 |  |
| A handler that panics gets 500 and the server keeps running | 🟢 Done | [a\_panicking\_handler\_gets\_500](https://github.com/openrattleorg/rattle/blob/main/stack/server/src/tests.rs) | 2026-12-20 |  |
| An example app: accounts, a page and a JSON API from the whole stack | 🟢 Done | [a\_person\_signs\_up\_and\_keeps\_notes\_through\_the\_api](https://github.com/openrattleorg/rattle/blob/main/stack/notes/src/tests.rs) | 2026-12-20 |  |
| Keep-alive: many requests on one connection | 🟢 Done | [two\_requests\_share\_one\_connection\_until\_one\_asks\_to\_close](https://github.com/openrattleorg/rattle/blob/main/stack/server/src/tests.rs) | 2026-12-19 |  |
| Chunked transfer encoding and streamed bodies | 🟢 Done | [a\_streamed\_response\_is\_chunked\_for\_http\_1\_1\_and\_until\_close\_for\_http\_1\_0](https://github.com/openrattleorg/rattle/blob/main/stack/server/src/tests.rs) | 2026-12-19 |  |
| WebSockets | 🟢 Done | [three\_messages\_come\_back\_in\_order\_and\_the\_close\_is\_clean](https://github.com/openrattleorg/rattle/blob/main/stack/client/src/tests/websocket.rs) | 2026-12-20 | [#274](https://github.com/openrattleorg/rattle/issues/274) |
| Serve static files with ETag and Range | 🟢 Done | [files\_are\_served\_over\_a\_real\_socket\_with\_etag\_range\_and\_conditions](https://github.com/openrattleorg/rattle/blob/main/stack/files/src/tests.rs) | 2026-12-20 |  |
| Middleware: logging, timeouts, CORS, compression | 🟢 Done | [text\_is\_compressed\_for\_a\_client\_that\_accepts\_gzip](https://github.com/openrattleorg/rattle/blob/main/stack/middleware/src/compress/tests.rs) | 2026-12-20 | [#276](https://github.com/openrattleorg/rattle/issues/276) |
| Cookies and signed sessions | 🟢 Done | [a\_session\_goes\_through\_the\_server\_and\_back](https://github.com/openrattleorg/rattle/blob/main/stack/session/src/tests.rs) | 2026-12-19 |  |
| Authentication: password hashing and bearer tokens | 🟢 Done | [the\_hs256\_example\_of\_rfc\_7515\_verifies](https://github.com/openrattleorg/rattle/blob/main/stack/auth/src/tests.rs) | 2026-12-20 | [#278](https://github.com/openrattleorg/rattle/issues/278) |
| An HTTP client | 🟢 Done | [the\_client\_talks\_to\_the\_stack\_server](https://github.com/openrattleorg/rattle/blob/main/stack/client/src/tests.rs) | 2026-12-19 | [#280](https://github.com/openrattleorg/rattle/issues/280) |
| An embedded SQL database | 🟢 Done | [what\_committed\_is\_there\_when\_it\_opens\_again](https://github.com/openrattleorg/rattle/blob/main/stack/db/src/tests.rs) | 2026-12-21 |  |
| A Postgres client | 🟢 Done | [a\_session\_signs\_in\_with\_scram\_asks\_and\_ends\_in\_order](https://github.com/openrattleorg/rattle/blob/main/stack/postgres/src/tests.rs) | 2026-12-20 |  |
| Structured logs and traces | 🟢 Done | [a\_line\_is\_time\_level\_message\_then\_the\_fields](https://github.com/openrattleorg/rattle/blob/main/stack/log/src/tests.rs) | 2026-12-20 |  |
| Configuration from the environment and arguments | 🟢 Done | [Rattle's own test suite](https://github.com/openrattleorg/rattle/blob/main/rattle/library/std/src/env.rt) |  |  |
| Background jobs and scheduled tasks | 🟢 Done | [a\_queue\_retries\_failures\_with\_doubling\_waits\_and\_shuts\_down\_gracefully](https://github.com/openrattleorg/rattle/blob/main/stack/jobs/src/tests.rs) | 2026-12-20 | [#284](https://github.com/openrattleorg/rattle/issues/284) |

**In development**

| Feature | Status | Proved by, or what is missing | Done on | Issue |
|---|---|---|---|---|
| An HTTP parser proved against a written grammar | 🟡 In dev | rattle/examples/http has the grammar and proofs in AnTT; the parser in Rattle is not written. |  | [#151](https://github.com/openrattleorg/rattle/issues/151) |
| HTTPS (TLS 1.3) | 🟡 In dev | Not finished |  | [#271](https://github.com/openrattleorg/rattle/issues/271) |
| HTTP/2 | 🟡 In dev | stack/http2 encodes and decodes HPACK header blocks (RFC 7541, checked against Appendix C.3 to C.5) and reads and writes all ten frame types (RFC 9113, section 6 rules checked) and keeps the server's stream states and flow-control windows (sections 5.1 and 6.9), and runs one server connection from bytes to request events and back. The server accepts cleartext HTTP/2 with prior knowledge on the same socket as HTTP/1.1. Still missing: TLS (ALPN h2). |  | [#272](https://github.com/openrattleorg/rattle/issues/272) |
| HTTP/3 over QUIC | 🟡 In dev | stack/http3 reads, writes and protects the packets of QUIC version 1 (RFC 9000, RFC 9001), compresses header fields with QPACK (RFC 9204, checked against Appendix B), and reads and writes the frames, settings, requests and responses of HTTP/3 (RFC 9114). Still missing: the connection (TLS handshake, streams, loss recovery, congestion control) and the server's UDP socket. |  | [#273](https://github.com/openrattleorg/rattle/issues/273) |
| Graceful shutdown on SIGTERM: finish open requests, then stop | 🟡 In dev | A program can stop the server cleanly (Stopper in stack/server/src/lib.rs); nothing catches SIGTERM yet, which needs unsafe or a crate. |  | [#279](https://github.com/openrattleorg/rattle/issues/279) |

**On the roadmap**

| Feature | Status | Proved by, or what is missing | Done on | Issue |
|---|---|---|---|---|
| An async server instead of a thread per connection | 🟤 Roadmap | Needs lib-async-executor. |  | [#270](https://github.com/openrattleorg/rattle/issues/270) |

</details>

<details><summary><b>Cloud and infrastructure: every feature</b> (38)</summary>

**Done**

| Feature | Status | Proved by, or what is missing | Done on | Issue |
|---|---|---|---|---|
| A minimal container image: static binary, scratch base, non-root | 🟢 Done | [65534](https://github.com/openrattleorg/rattle/blob/main/stack/cloud/smoke.sh) | 2026-12-20 |  |
| Build and smoke-test the image on x86-64 and arm64 in CI | 🟢 Done | [ubuntu-24.04-arm](https://github.com/openrattleorg/rattle/blob/main/.github/workflows/stack-cloud.yml) | 2026-12-20 |  |
| Deploy templates for common hosts (Fly, Cloud Run, Kubernetes) | 🟢 Done | [each\_file\_names\_the\_image\_port\_and\_health\_path](https://github.com/openrattleorg/rattle/blob/main/stack/deploy/src/tests.rs) | 2026-12-20 |  |
| Serverless functions | 🟢 Done | [the\_loop\_answers\_each\_invocation\_and\_reports\_a\_bad\_one](https://github.com/openrattleorg/rattle/blob/main/stack/serverless/src/tests.rs) | 2026-12-20 |  |
| Health checks and metrics endpoints | 🟢 Done | [the\_endpoints\_work\_over\_a\_real\_socket](https://github.com/openrattleorg/rattle/blob/main/stack/metrics/src/tests.rs) | 2026-12-19 |  |

**In development**

| Feature | Status | Proved by, or what is missing | Done on | Issue |
|---|---|---|---|---|
| Google Cloud: read and write Cloud Storage from a Rattle server | 🟡 In dev | The Cloud Run deploy file works (cloud-deploy-templates); no storage client yet. |  | [#70](https://github.com/openrattleorg/rattle/issues/70) |
| AWS: read and write S3 with signed requests from a Rattle server | 🟡 In dev | The Lambda runtime works (cloud-serverless); no request signing or S3 client yet. |  | [#70](https://github.com/openrattleorg/rattle/issues/70) |
| Oracle Cloud: read and write Object Storage | 🟡 In dev | Needs the S3 client of infra-aws first; Oracle offers the same API. |  | [#70](https://github.com/openrattleorg/rattle/issues/70) |
| Backblaze: read and write B2 storage | 🟡 In dev | Needs the S3 client of infra-aws first; B2 offers the same API. |  | [#70](https://github.com/openrattleorg/rattle/issues/70) |
| The Kubernetes deploy file run on GKE, EKS, AKS and OKE | 🟡 In dev | The deploy file is made and tested as text (cloud-deploy-templates); no managed cluster has run it. |  | [#70](https://github.com/openrattleorg/rattle/issues/70) |
| Managed Postgres on each cloud, over TLS | 🟡 In dev | stack/postgres works without TLS, so only on a private network; managed databases want TLS. |  | [#70](https://github.com/openrattleorg/rattle/issues/70) |

**On the roadmap**

| Feature | Status | Proved by, or what is missing | Done on | Issue |
|---|---|---|---|---|
| Publish signed images to a registry | 🟤 Roadmap | Publishing needs the owner's approval; nothing is pushed today. |  | [#285](https://github.com/openrattleorg/rattle/issues/285) |
| Azure: a deploy file for Container Apps | 🟤 Roadmap | No Azure deploy file yet. |  | [#70](https://github.com/openrattleorg/rattle/issues/70) |
| Azure: read and write Blob Storage | 🟤 Roadmap | No Azure storage client yet. |  | [#70](https://github.com/openrattleorg/rattle/issues/70) |
| AWS: a deploy file for containers on ECS | 🟤 Roadmap | No ECS deploy file yet. |  | [#70](https://github.com/openrattleorg/rattle/issues/70) |
| Oracle Cloud: a deploy file for Container Instances | 🟤 Roadmap | No Oracle Cloud deploy file yet. |  | [#70](https://github.com/openrattleorg/rattle/issues/70) |
| Google Cloud: serverless functions | 🟤 Roadmap | Only the AWS Lambda loop exists (cloud-serverless). |  | [#70](https://github.com/openrattleorg/rattle/issues/70) |
| Azure: serverless functions | 🟤 Roadmap | Only the AWS Lambda loop exists (cloud-serverless). |  | [#70](https://github.com/openrattleorg/rattle/issues/70) |
| Oracle Cloud: serverless functions | 🟤 Roadmap | Only the AWS Lambda loop exists (cloud-serverless). |  | [#70](https://github.com/openrattleorg/rattle/issues/70) |
| Push images to each cloud's own registry | 🟤 Roadmap | Nothing is pushed today, see cloud-registry. |  | [#70](https://github.com/openrattleorg/rattle/issues/70) |
| Read secrets from each cloud's secret store | 🟤 Roadmap | Configuration comes from the environment only (backend-config-env). |  | [#70](https://github.com/openrattleorg/rattle/issues/70) |
| Message queues: send and receive jobs | 🟤 Roadmap | Background jobs run inside one server (backend-jobs); no queue client yet. |  | [#70](https://github.com/openrattleorg/rattle/issues/70) |
| Run a job on a schedule from the cloud | 🟤 Roadmap | Schedules run inside one server only (backend-jobs). |  | [#70](https://github.com/openrattleorg/rattle/issues/70) |
| Publish a static site to storage behind a CDN | 🟤 Roadmap | Static pages build (ui-ssg); no command publishes them. |  | [#70](https://github.com/openrattleorg/rattle/issues/70) |
| Send logs and metrics to each cloud's monitoring | 🟤 Roadmap | Logs are JSON lines and a metrics endpoint exists (cloud-health-metrics); nothing sends them on. |  | [#70](https://github.com/openrattleorg/rattle/issues/70) |
| Deploy from GitHub Actions to each cloud | 🟤 Roadmap | CI builds and tests the image (cloud-multi-arch-ci); no step deploys it. |  | [#70](https://github.com/openrattleorg/rattle/issues/70) |
| Describe the whole setup as code | 🟤 Roadmap | No templates yet. |  | [#70](https://github.com/openrattleorg/rattle/issues/70) |
| Document and key-value databases of the clouds | 🟤 Roadmap | No client yet. |  | [#70](https://github.com/openrattleorg/rattle/issues/70) |
| Data warehouses: load rows and run queries | 🟤 Roadmap | No client yet. |  | [#70](https://github.com/openrattleorg/rattle/issues/70) |
| AI models hosted by a cloud, called from a server | 🟤 Roadmap | No client yet. |  | [#70](https://github.com/openrattleorg/rattle/issues/70) |
| Google Cloud: Spanner database | 🟤 Roadmap | No client yet. |  | [#70](https://github.com/openrattleorg/rattle/issues/70) |
| AWS: Aurora DSQL database | 🟤 Roadmap | No client yet, and no signed sign-in tokens for it. |  | [#70](https://github.com/openrattleorg/rattle/issues/70) |
| AWS: Lambda@Edge functions beside the CDN | 🟤 Roadmap | The Lambda runtime works (cloud-serverless); nothing handles its CDN events yet. |  | [#70](https://github.com/openrattleorg/rattle/issues/70) |
| Azure: sign in with Entra ID | 🟤 Roadmap | No client yet. |  | [#70](https://github.com/openrattleorg/rattle/issues/70) |
| Oracle Cloud: Autonomous Database | 🟤 Roadmap | No Oracle Database driver yet. |  | [#70](https://github.com/openrattleorg/rattle/issues/70) |
| Backblaze: the native B2 API, beside the S3 one | 🟤 Roadmap | No client yet. |  | [#70](https://github.com/openrattleorg/rattle/issues/70) |
| GitHub: sign in with GitHub | 🟤 Roadmap | No client yet. |  | [#70](https://github.com/openrattleorg/rattle/issues/70) |
| GitHub: publish built programs as a release | 🟤 Roadmap | No action or command publishes an app yet. |  | [#70](https://github.com/openrattleorg/rattle/issues/70) |

</details>

<details><summary><b>GPUs, accelerators and Python: every feature</b> (24)</summary>

**In development**

| Feature | Status | Proved by, or what is missing | Done on | Issue |
|---|---|---|---|---|
| Run kernels on NVIDIA GPUs (CUDA-compatible PTX, not a CUDA clone) | 🟡 In dev | Not finished |  | [#297](https://github.com/openrattleorg/rattle/issues/297) |
| Write Python extension modules and ship wheels | 🟡 In dev | Designed in rfcs/0000-python-interop.md; needs repr(C). |  | [#302](https://github.com/openrattleorg/rattle/issues/302) |
| PyTorch operators written in Rattle (torch.library) | 🟡 In dev | CPU example in rattle/examples/pytorch needs test\_ops.py run against the joined Rattle library on x86-64 Linux. |  | [#303](https://github.com/openrattleorg/rattle/issues/303) |
| NVIDIA: load a kernel, copy memory and launch it | 🟡 In dev | rattle/examples/ptx-host does it from a Rust host; a Rattle host is not built yet. |  | [#22](https://github.com/openrattleorg/rattle/issues/22) |
| NVIDIA: call cuBLAS | 🟡 In dev | rattle/examples/ptx-host calls cuBLAS from a Rust host; a Rattle host is not built yet. |  | [#22](https://github.com/openrattleorg/rattle/issues/22) |
| A formal model of PTX, for proofs about kernels | 🟡 In dev | Not finished. |  | [#22](https://github.com/openrattleorg/rattle/issues/22) |

**On the roadmap**

| Feature | Status | Proved by, or what is missing | Done on | Issue |
|---|---|---|---|---|
| Run kernels on AMD GPUs (ROCm / HIP) | 🟤 Roadmap | Not finished |  | [#298](https://github.com/openrattleorg/rattle/issues/298) |
| Run kernels through Vulkan or OpenCL (SPIR-V) | 🟤 Roadmap | Not finished |  | [#299](https://github.com/openrattleorg/rattle/issues/299) |
| Run kernels on Apple GPUs (Metal) | 🟤 Roadmap | Not finished |  | [#300](https://github.com/openrattleorg/rattle/issues/300) |
| Run on Google TPU and AWS Trainium / Inferentia through StableHLO | 🟤 Roadmap | Not finished |  | [#24](https://github.com/openrattleorg/rattle/issues/24) |
| Portable SIMD on the CPU | 🟤 Roadmap | core::arch is missing (lang-inline-asm). |  | [#301](https://github.com/openrattleorg/rattle/issues/301) |
| AMD: load a kernel, copy memory and launch it | 🟤 Roadmap | Not built yet. |  | [#22](https://github.com/openrattleorg/rattle/issues/22) |
| Vulkan and OpenCL: load a kernel, copy memory and launch it | 🟤 Roadmap | Not built yet. |  | [#22](https://github.com/openrattleorg/rattle/issues/22) |
| Apple Metal: load a kernel, copy memory and launch it | 🟤 Roadmap | Not built yet. |  | [#22](https://github.com/openrattleorg/rattle/issues/22) |
| TPU and Trainium: hand a program to the runtime and run it | 🟤 Roadmap | Not built yet. |  | [#24](https://github.com/openrattleorg/rattle/issues/24) |
| AMD: call rocBLAS | 🟤 Roadmap | Not built yet. |  | [#22](https://github.com/openrattleorg/rattle/issues/22) |
| Apple: call Metal Performance Shaders | 🟤 Roadmap | Not built yet. |  | [#22](https://github.com/openrattleorg/rattle/issues/22) |
| Share arrays with Python without copying (NumPy, DLPack) | 🟤 Roadmap | Not built yet. |  | [#26](https://github.com/openrattleorg/rattle/issues/26) |
| Use several devices at once | 🟤 Roadmap | Not built yet. |  | [#22](https://github.com/openrattleorg/rattle/issues/22) |
| Use several TPU or Trainium chips at once | 🟤 Roadmap | Not built yet. |  | [#24](https://github.com/openrattleorg/rattle/issues/24) |
| Test on real GPUs in CI | 🟤 Roadmap | CI has no GPU runner; the hardware test of rattle/examples/ptx-host is run by hand. |  | [#22](https://github.com/openrattleorg/rattle/issues/22) |
| Test on real TPU and Trainium in CI | 🟤 Roadmap | CI has no such runner. |  | [#24](https://github.com/openrattleorg/rattle/issues/24) |
| A formal model of SPIR-V, for proofs about kernels | 🟤 Roadmap | Not built yet. |  | [#22](https://github.com/openrattleorg/rattle/issues/22) |
| A formal model of StableHLO, for proofs about programs | 🟤 Roadmap | Not built yet. |  | [#24](https://github.com/openrattleorg/rattle/issues/24) |

</details>

[#1]: https://github.com/openrattleorg/rattle/issues/1
[#14]: https://github.com/openrattleorg/rattle/issues/14
[#15]: https://github.com/openrattleorg/rattle/issues/15
[#16]: https://github.com/openrattleorg/rattle/issues/16
[#19]: https://github.com/openrattleorg/rattle/issues/19
[#20]: https://github.com/openrattleorg/rattle/issues/20
[#21]: https://github.com/openrattleorg/rattle/issues/21
[#22]: https://github.com/openrattleorg/rattle/issues/22
[#24]: https://github.com/openrattleorg/rattle/issues/24
[#26]: https://github.com/openrattleorg/rattle/issues/26
[#70]: https://github.com/openrattleorg/rattle/issues/70
[#285]: https://github.com/openrattleorg/rattle/issues/285
[#297]: https://github.com/openrattleorg/rattle/issues/297
[#298]: https://github.com/openrattleorg/rattle/issues/298
[#299]: https://github.com/openrattleorg/rattle/issues/299
[#300]: https://github.com/openrattleorg/rattle/issues/300
[#302]: https://github.com/openrattleorg/rattle/issues/302
[#303]: https://github.com/openrattleorg/rattle/issues/303
[#1194]: https://github.com/openrattleorg/rattle/issues/1194

<!-- support:end -->

## Good places to help

| Area | Examples | Needs a Rattle build? |
|---|---|---|
| Docs | Typos, unclear steps, more examples in the guide | No |
| AnTT tooling | `antt-lsp`, formatter, error messages | No, AnTT builds with Cargo |
| Mac | AnTT builds and caches on Apple silicon: [how](antt/docs/building-on-macos.md) | No |
| Proofs and examples | New verified programs among [the examples](rattle/examples) | Yes |
| Compiler and library | Diagnostics, library functions with contracts | Yes |
| Research | The [open questions](#open-questions) below | Open an issue first |

On a Mac, start with [AnTT](antt/docs/building-on-macos.md): it builds in about ten minutes. The full Rattle compiler builds on x86-64 Linux and takes hours; on a Mac an x86-64 Linux VM works. The aim is Linux, macOS, Windows, iOS, Android, the web, ARM64, RISC-V and GPUs. [The roadmap](ROADMAP.yaml) has a tracking issue for each.

## How we work

- Every contribution is welcome, whoever or whatever wrote it. Say if an LLM helped. The PR template asks.
- You are responsible for your PR. Be ready to explain it.
- Proofs are checked by AnTT, so a proof that passes counts, however it was written.
- Changes to the [trusted base](CONTRIBUTING.yaml) get a careful human review, because one bug there can make false proofs pass.
- Be kind. Many people here are new to formal verification.

---

*The rest of this README is from upstream and describes Rattle as Anthropic released it.*

> [!WARNING]
> Rattle is not security audited, so it should not be used for deployment or verification of untrusted or malicious code.

Rattle is a Rust-like, dependently-typed language with the following goals:

- **Correctness**: Rattle enables end-to-end verification of general-purpose programs, all the way down to their executable's bytes running on the target processor. It includes memory safety by default but scales up to functional correctness proofs of large systems, and it clearly states its assumptions on its environment.
- **Fast compilation**: Rattle aims for 10x faster debug builds than Rust and fast incremental builds, with less than 100ms from an edit to a binary in incremental mode.
- **Fast binaries**: Rattle is as expressive as Rust and is suitable for low-level systems programming, from OS kernels and drivers to language runtimes to distributed systems. It has a fully verified, self-hosted O3 backend that is competitive with LLVM O3.

We built Rattle to enable the development of high-performance, general-purpose programs with strong correctness guarantees and a relatively small trusted codebase. Our design of Rattle is intended to scale to large codebases and with increasing model intelligence, where smarter models can assist with mechanizing the proofs for increasingly complex implementations. We believe formal verification of programs is a critical technology for enabling the correct and secure development of software when LLMs write most code.

This repository contains several major artifacts:

| Folder | Contents |
|---|---|
| [`rattle/`](rattle/README.md) | The Rattle language: its compiler, program logic, standard library and examples |
| [`antt/`](antt/README.md) | AnTT, the dependent type theory and proof assistant in which contracts and proofs are written |
| [`x86-model/`](x86-model/README.md) | A formal model of x86 processors and Linux processes, in both Lean and AnTT |

## Overview

Rattle functions are annotated with `requires` and `ensures` contracts, which are expressed in AnTT. For example, this accessor of [a `Vec`](rattle/tests/programs/vec/vec/src/lib.rt) has no bounds check, since each caller proves that the index is in bounds.

```rattle
#[total]
pub fn at(&self, index: usize) -> &T
    requires { index < length self.now }
    ensures { specs.IsAt self.now index result.now }
{
    unsafe { &*self.buffer.as_ptr().add(index) }
}
```

Rattle has fully defined formal semantics on its MIR, the compiler's intermediate representation, and a function's contracts are lifted into proof obligations over its MIR. The compiler then lowers MIR into an x86 Linux executable via its verified backends, and each backend has to prove that it preserves the original program's semantics. Because the surface language does not currently have defined semantics, the frontend's compilation of Rattle source to MIR is trusted. 

The compiler itself is [bootstrapped directly from AnTT](rattle/README.md#bootstrapping). See [the threat model](rattle/docs/THREAT_MODEL.md) for more details.

## Demos

### Rattle

- [A verified compiler](rattle/examples/exprc/README.md) from a small expression language to x86 executables. Its specification is just an interpreter, and its theorem is one line: when Linux loads and runs the bytes it emits, they print what the interpreter returns.
- [A verified zlib](rattle/examples/zlib/README.md) that decompresses whole files about 1.5x as fast as libdeflate, the fastest unverified library in our preliminary benchmark. Three implementations meet the same 500-line specification, and even the inline AVX-512 assembly is proved.
- [A verified ray tracer](rattle/examples/ray_tracer/README.md), proved from the physics over real numbers down to floating point, SIMD and threads. Its specification is proven to converge to the rendering equation, and the implementation is competitive with industry ray tracers on millions of shapes (preliminary).

### AnTT

- [Nearly all of Lean's Mathlib](antt/mathlib/README.md), as an AnTT library: over 230,000 theorems, translated and checked.
- [An existing Lean proof of the Generalized Riemann Hypothesis](antt/mathlib/README.md), based on Levent Alpöge's proof with Claude, and translated into 1.4 GB of AnTT proof terms and checked. The same checker that verifies your Rattle programs scales to research mathematics. Note that this proof has not been peer-reviewed yet.

### The formal x86 processor model

- [Linux boots on the model](x86-model/x86-examples/README.md), from reset to a shell on four processors. It can also boot a second Linux inside a virtual machine. The model is executable (in Lean) and complete enough to run a real kernel.
- [Full user-space applications](x86-model/x86-examples/README.md), such as GCC, Python, Java with its JIT, nginx and Doom run. Even Lean runs on the model, where it checks a proof about the model while running on the model.
- [A verified compiler for a small expression language in Lean](x86-model/x86-demo/README.md), the counterpart of the Rattle one, shows how to prove programs against the model.

## Getting Started

- To write Rattle programs, [build the compiler](rattle/README.md#building-from-source) and read [the guide](rattle/docs/GUIDE.md).
- To learn AnTT, read [the primer](antt/docs/primer.md).
- To work with an AI model, give it [the skills](skills). They follow the Agent Skills format, so you can copy them into your tool's folder of skills.
- To run binaries on the x86 processor model, follow [its build instructions](x86-model/README.md#building) and look at [the demo applications](x86-model/x86-examples/README.md).

## Security considerations

[The threat model](rattle/docs/THREAT_MODEL.md) enumerates the trusted base, and lists known holes. [AnTT's README](antt/README.md#trusted-base) describes the proof checker's trusted base.

- AnTT and Rattle both have known holes, and there may be more. Please do not use either for production use cases.
- Bootstrapping the Rattle toolchain depends on AnTT, which is currently unverified, which then uses the Rust toolchain. Theorems about Rattle's compiler do not strictly carry over to the `rattle` executable since it statically links AnTT and musl.
- Our proofs end at a model of x86 and Linux, whose match with the real ones is tested, not proved. It makes assumptions about its environment, and nothing checks them at run time. For example, it assumes the processor and kernel have no bugs, no debugger is attached, and nobody (including the program itself) writes to its memory through `/proc`. See [the threat model summary](rattle/docs/THREAT_MODEL.md#the-machine) and the full lists of assumptions for [Linux](x86-model/x86-user/docs/CLAIM.md) and [the processor](x86-model/x86/docs/CLAIM.md).
- A check does not defend against hostile build files or forged caches. Do not share AnTT's or Bazel's cache with people or jobs that you do not trust.
- Rattle makes no guarantees for a program that's built without proofs.
- The scripts under `tools` and `tests` folders are for trusted input only.

## Open questions

- **Effects**: Contracts can say which system calls a function makes and whether it may panic or fail to terminate, but each statement has its own mechanism. Can we unify these with an effect system in the surface language?
- **Contract legibility**: How can we make contracts legible to human readers that aren't familiar with AnTT? And how can we design the "pit of success" for adopting formal methods?
- **Proving abort-freedom with stack and heap overflows**: Rattle's semantics model stack and heap overflows but currently don't provide a mechanism to rule them out. How should resource bounds look in contracts and get passed to the optimizing backend?
- **Proving liveness and constant time**: We can prove termination but can't show liveness or security properties around timing or side channels.
- **Proving FFI**: Calls to C take their declared contract as an axiom, and no theorem covers the resulting executable. Is there a way we can easily compose theorems across languages?
- **Rattle for kernel development**: Rattle is ideal for high assurance kernel development but needs a freestanding target, model of the hardware, and assembly stubs that don't conform to the calling convention.
- **More targets**: How should library crates be proven across multiple target architectures and operating systems? We currently only support x86-64 Linux with no glibc.
- **Scaling verification**: Rattle currently verifies a single userspace Linux process. How can it scale up to theorems for large distributed systems?
- **Incremental adoption**: How can we make it easy to incrementally adopt Rattle within an existing Rust crate graph as well as from other language ecosystems, like JavaScript, the JVM, and .NET?
- **Toolchain and package management**: Rattle currently assumes a monorepo-like setup driven by Bazel and doesn't provide any package registry.

## Acknowledgments

Rattle builds on decades of work from the programming languages community. We owe the most to:

- **Rust**: Rattle's syntax, type system, MIR, and standard library all follow Rust's, and our borrow checker follows Polonius. Our design for pinning comes from withoutboats's articles, especially Pinned Places (withoutboats, 2024).
- **RustBelt and its successors**: Our program logic builds on Iris (Jung et al., JFP 2018), RustBelt (Jung et al., POPL 2018), RustBelt Meets Relaxed Memory (Dang et al., POPL 2020), RustHornBelt (Matsushita et al., PLDI 2022), RefinedRust (Gäher et al., PLDI 2024) and its follow-up (Gäher et al., OOPSLA 2026), and Nola (Matsushita et al., PLDI 2025).
- **Semantics**: MIR's semantics draw on MiniRust, Miri (Jung et al., POPL 2026), Interaction Trees (Xia et al., POPL 2020), Choice Trees (Chappe et al., POPL 2023), and VIP (Lepigre et al., POPL 2022).
- **Termination and deadlock freedom**: We follow Deadlock-Free Channels and Locks (Leino et al., ESOP 2010), Modular Termination Verification (Jacobs et al., ECOOP 2015), and Ghost Signals (Reinhard et al., CAV 2021).
- **Verified compilation**: Our backend's proofs follow the papers on CompCert (Leroy, CACM 2009) and Concurrent CompCert (Cuellar et al., Princeton TR 2020), along with Sequential Reasoning for Optimizing Compilers under Weak Memory Concurrency (Cho et al., PLDI 2022).
- **Compilers and runtimes**: We take our approach to generics from Swift, many optimizations from LLVM, our compiler's data-oriented design from Zig, and our allocator's design from Mimalloc (Leijen et al., APLAS 2019).
- **Type theory**: AnTT implements Cartesian cubical type theory (Angiuli et al., MSCS 2021) with higher inductive types (Cavallo et al., POPL 2019). It draws on cooltt, redtt, Agda, and András Kovács's cctt and smalltt, and its libraries follow Lean and Mathlib.
- **Processor and memory modeling**: We implement a standard non-deterministic operational semantics that describe x86 processors. The instruction semantics are based on the Intel and AMD manuals, as well as on synthesis of observed experimental data, similar to Stratified Synthesis (Heule et al., PLDI 2016). We implement an x86-TSO memory model (Sewell et al., CACM 2010).

See [Rattle's related work](rattle/RELATED_WORK.md), [AnTT's sources](antt/docs/sources.md), and [the notices](NOTICE) for the full lists.

## License

Copyright 2026 Anthropic PBC

The code is under the [Apache License 2.0](LICENSE), except where a folder's `NOTICE` or license file says otherwise. [`NOTICE`](NOTICE) lists the notices for the work of others.

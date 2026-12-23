//! The keys the components answer, read from the platform's key names.

/// A key press, independent of the renderer.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Key {
    Up,
    Down,
    Left,
    Right,
    Home,
    End,
    PageUp,
    PageDown,
    Enter,
    Space,
    Escape,
    Tab,
    /// Shift+Tab.
    BackTab,
    /// The menu key, or Shift+F10 on a keyboard without one.
    Menu,
    /// A printable character, for typeahead.
    Char(char),
}

impl Key {
    /// The key a renderer reports by its web name (`"ArrowDown"`, `" "`,
    /// `"Escape"`, `"a"` ...). `None` for keys the components ignore.
    pub fn from_name(name: &str, shift: bool) -> Option<Key> {
        Some(match name {
            "ArrowUp" | "Up" => Key::Up,
            "ArrowDown" | "Down" => Key::Down,
            "ArrowLeft" | "Left" => Key::Left,
            "ArrowRight" | "Right" => Key::Right,
            "Home" => Key::Home,
            "End" => Key::End,
            "PageUp" => Key::PageUp,
            "PageDown" => Key::PageDown,
            "Enter" => Key::Enter,
            " " | "Spacebar" => Key::Space,
            "Escape" | "Esc" => Key::Escape,
            "Tab" if shift => Key::BackTab,
            "Tab" => Key::Tab,
            "ContextMenu" => Key::Menu,
            "F10" if shift => Key::Menu,
            other => {
                let mut chars = other.chars();
                match (chars.next(), chars.next()) {
                    (Some(c), None) if !c.is_control() => Key::Char(c),
                    _ => return None,
                }
            }
        })
    }
}

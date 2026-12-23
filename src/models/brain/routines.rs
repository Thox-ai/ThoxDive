// Copyright (c) 2026 THOX.ai LLC. Licensed under MIT OR Apache-2.0. See NOTICE.md.
//! Named keyboard routines for a text-only Brain.
//!
//! THOX fork addition (not in upstream ThoxDive). In live sessions a 2B model
//! knew what it wanted ("a new tab", "the history page") far more reliably
//! than which keys do it, and it lost the thread when a job took several
//! calls. A routine is one tool call that names the job. This module rewrites
//! it into something the control layer already understands: a single key
//! chord for the host OS, or a native semantic action. Nothing here executes
//! anything, and every rewritten call still passes the upstream validator and
//! the local safety gate.
use serde_json::{Value, json};

/// The desktop the binary was built for, which is the one it controls.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(in crate::models) enum Os {
    Linux,
    Mac,
    Windows,
}

impl Os {
    pub(in crate::models) const fn current() -> Self {
        if cfg!(target_os = "macos") {
            Self::Mac
        } else if cfg!(target_os = "windows") {
            Self::Windows
        } else {
            Self::Linux
        }
    }

    /// The modifier most shortcuts hang off.
    const fn primary(self) -> &'static str {
        match self {
            Self::Mac => "Cmd",
            Self::Linux | Self::Windows => "Ctrl",
        }
    }
}

/// What one routine becomes.
#[derive(Clone, Debug, PartialEq, Eq)]
pub(in crate::models) enum Expansion {
    /// Press one chord.
    Key(Vec<&'static str>),
    /// Hand the routine's `text` to this native semantic intent as its target.
    Semantic(&'static str),
}

/// Every routine a text-only Brain is offered, in the order the tool lists
/// them. The second field says whether `text` is required.
pub(in crate::models) const ROUTINES: [(&str, bool); 23] = [
    ("open_address", true),
    ("launch_app", true),
    ("switch_window", true),
    ("new_tab", false),
    ("close_tab", false),
    ("reopen_tab", false),
    ("next_tab", false),
    ("previous_tab", false),
    ("reload", false),
    ("history", false),
    ("back", false),
    ("forward", false),
    ("address_bar", false),
    ("find", false),
    ("new_window", false),
    ("save", false),
    ("copy", false),
    ("cut", false),
    ("paste", false),
    ("select_all", false),
    ("undo", false),
    ("redo", false),
    ("delete", false),
];

/// Names a model reaches for that mean one of the routines above. Matching
/// them costs nothing and saves a refused call.
const ALIASES: [(&str, &str); 22] = [
    ("open_url", "open_address"),
    ("go_to_address", "open_address"),
    ("go_to", "open_address"),
    ("goto", "open_address"),
    ("navigate", "open_address"),
    ("navigate_to", "open_address"),
    ("navigate_to_url", "open_address"),
    ("open_page", "open_address"),
    ("open_app", "launch_app"),
    ("start_app", "launch_app"),
    ("launch", "launch_app"),
    ("focus_window", "switch_window"),
    ("switch_app", "switch_window"),
    ("switch_to", "switch_window"),
    ("open_tab", "new_tab"),
    ("open_new_tab", "new_tab"),
    ("prev_tab", "previous_tab"),
    ("refresh", "reload"),
    ("open_history", "history"),
    ("focus_address_bar", "address_bar"),
    ("find_in_page", "find"),
    ("delete_selection", "delete"),
];

/// Lower-case, underscore-separated, with known aliases folded in. Returns
/// `None` for a name that is not a routine.
pub(in crate::models) fn canonical(name: &str) -> Option<&'static str> {
    let folded: String = name
        .trim()
        .chars()
        .map(|c| match c {
            ' ' | '-' | '.' => '_',
            c => c.to_ascii_lowercase(),
        })
        .collect();
    let folded = ALIASES
        .iter()
        .find(|(alias, _)| *alias == folded)
        .map_or(folded.as_str(), |(_, routine)| *routine);
    ROUTINES
        .iter()
        .find(|(routine, _)| *routine == folded)
        .map(|(routine, _)| *routine)
}

pub(in crate::models) fn needs_text(routine: &str) -> bool {
    ROUTINES
        .iter()
        .any(|(name, text)| *name == routine && *text)
}

/// The rewrite for a canonical routine name on one OS.
///
/// The Linux and Windows chords are the common ones for Chromium-family and
/// Firefox browsers and for ordinary editors. The macOS column follows the
/// platform's conventions and has not been run on a Mac.
pub(in crate::models) fn expand(routine: &str, os: Os) -> Option<Expansion> {
    let primary = os.primary();
    let mac = os == Os::Mac;
    let chord: Vec<&'static str> = match routine {
        "open_address" => return Some(Expansion::Semantic("open_url")),
        "launch_app" => return Some(Expansion::Semantic("launch_app")),
        "switch_window" => return Some(Expansion::Semantic("focus_window")),
        "new_tab" => vec![primary, "t"],
        "close_tab" => vec![primary, "w"],
        "reopen_tab" => vec![primary, "Shift", "t"],
        "next_tab" => vec!["Ctrl", "Tab"],
        "previous_tab" => vec!["Ctrl", "Shift", "Tab"],
        "reload" => vec![primary, "r"],
        "history" if mac => vec!["Cmd", "y"],
        "history" => vec!["Ctrl", "h"],
        "back" if mac => vec!["Cmd", "["],
        "back" => vec!["Alt", "Left"],
        "forward" if mac => vec!["Cmd", "]"],
        "forward" => vec!["Alt", "Right"],
        "address_bar" => vec![primary, "l"],
        "find" => vec![primary, "f"],
        "new_window" => vec![primary, "n"],
        "save" => vec![primary, "s"],
        "copy" => vec![primary, "c"],
        "cut" => vec![primary, "x"],
        "paste" => vec![primary, "v"],
        "select_all" => vec![primary, "a"],
        "undo" => vec![primary, "z"],
        "redo" if os == Os::Windows => vec!["Ctrl", "y"],
        "redo" => vec![primary, "Shift", "z"],
        "delete" => vec!["Delete"],
        _ => return None,
    };
    Some(Expansion::Key(chord))
}

/// The tool a text-only Brain is offered. One flat list of names: a small
/// model picks from a list more reliably than it fills a nested schema.
pub(in crate::models) fn declaration() -> Value {
    let names: Vec<&str> = ROUTINES.iter().map(|(name, _)| *name).collect();
    json!({
        "name": "routine",
        "description": "Do one named job in the active app. Use it whenever one fits: it presses the right keys for this computer. Web: open_address (text = the address), new_tab, close_tab, reopen_tab, next_tab, previous_tab, reload, history, back, forward, address_bar, find. Editing: save, copy, cut, paste, select_all, undo, redo, delete. Apps: launch_app (text = app name), switch_window (text = window title or app), new_window.",
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "enum": names},
                "text": {
                    "type": "string",
                    "description": "Only for open_address, launch_app and switch_window."
                }
            },
            "required": ["name"]
        }
    })
}

/// Shown to a model that asked for a routine that does not exist.
pub(in crate::models) fn unknown(name: &str) -> String {
    let names: Vec<&str> = ROUTINES.iter().map(|(name, _)| *name).collect();
    let name: String = name.chars().take(40).collect();
    format!(
        "UNKNOWN_ROUTINE: {name:?} is not a routine. Use one of: {}. For anything else use key or text.",
        names.join(", ")
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    const ALL: [Os; 3] = [Os::Linux, Os::Mac, Os::Windows];

    #[test]
    fn every_listed_routine_expands_on_every_os_and_nothing_else_does() {
        for os in ALL {
            for (routine, _) in ROUTINES {
                assert!(expand(routine, os).is_some(), "{routine} on {os:?}");
            }
            assert_eq!(expand("format_disk", os), None);
            assert_eq!(expand("", os), None);
        }
    }

    #[test]
    fn the_primary_modifier_follows_the_os() {
        let key = |routine, os| match expand(routine, os) {
            Some(Expansion::Key(chord)) => chord,
            other => panic!("{routine}: {other:?}"),
        };
        assert_eq!(key("new_tab", Os::Linux), ["Ctrl", "t"]);
        assert_eq!(key("new_tab", Os::Windows), ["Ctrl", "t"]);
        assert_eq!(key("new_tab", Os::Mac), ["Cmd", "t"]);
        assert_eq!(key("save", Os::Mac), ["Cmd", "s"]);
        assert_eq!(key("select_all", Os::Linux), ["Ctrl", "a"]);
        // Tab switching keeps Ctrl on every OS.
        for os in ALL {
            assert_eq!(key("next_tab", os), ["Ctrl", "Tab"]);
            assert_eq!(key("previous_tab", os), ["Ctrl", "Shift", "Tab"]);
            assert_eq!(key("delete", os), ["Delete"]);
        }
    }

    #[test]
    fn shortcuts_that_differ_by_os_are_spelled_out() {
        let key = |routine, os| match expand(routine, os) {
            Some(Expansion::Key(chord)) => chord,
            other => panic!("{routine}: {other:?}"),
        };
        assert_eq!(key("history", Os::Linux), ["Ctrl", "h"]);
        assert_eq!(key("history", Os::Windows), ["Ctrl", "h"]);
        assert_eq!(key("history", Os::Mac), ["Cmd", "y"]);
        assert_eq!(key("back", Os::Linux), ["Alt", "Left"]);
        assert_eq!(key("back", Os::Mac), ["Cmd", "["]);
        assert_eq!(key("forward", Os::Windows), ["Alt", "Right"]);
        assert_eq!(key("forward", Os::Mac), ["Cmd", "]"]);
        assert_eq!(key("redo", Os::Linux), ["Ctrl", "Shift", "z"]);
        assert_eq!(key("redo", Os::Mac), ["Cmd", "Shift", "z"]);
        assert_eq!(key("redo", Os::Windows), ["Ctrl", "y"]);
    }

    #[test]
    fn the_three_text_routines_become_native_semantic_actions() {
        for os in ALL {
            assert_eq!(
                expand("open_address", os),
                Some(Expansion::Semantic("open_url"))
            );
            assert_eq!(
                expand("launch_app", os),
                Some(Expansion::Semantic("launch_app"))
            );
            assert_eq!(
                expand("switch_window", os),
                Some(Expansion::Semantic("focus_window"))
            );
        }
        let with_text: Vec<_> = ROUTINES
            .iter()
            .filter(|(_, text)| *text)
            .map(|(name, _)| *name)
            .collect();
        assert_eq!(with_text, ["open_address", "launch_app", "switch_window"]);
        assert!(needs_text("open_address") && !needs_text("new_tab") && !needs_text("nope"));
    }

    #[test]
    fn names_are_matched_the_way_a_model_writes_them() {
        for (written, routine) in [
            ("new_tab", "new_tab"),
            ("New Tab", "new_tab"),
            (" new-tab ", "new_tab"),
            ("open_url", "open_address"),
            ("navigate_to_url", "open_address"),
            ("Go To Address", "open_address"),
            ("refresh", "reload"),
            ("focus_window", "switch_window"),
            ("open_history", "history"),
            ("SELECT_ALL", "select_all"),
        ] {
            assert_eq!(canonical(written), Some(routine), "{written:?}");
        }
        for written in ["", "click", "stop", "rm -rf", "new_tab; reload"] {
            assert_eq!(canonical(written), None, "{written:?}");
        }
    }

    #[test]
    fn every_alias_points_at_a_real_routine_and_shadows_none() {
        for (alias, routine) in ALIASES {
            assert!(
                ROUTINES.iter().any(|(name, _)| *name == routine),
                "{alias} -> {routine}"
            );
            assert!(
                !ROUTINES.iter().any(|(name, _)| *name == alias),
                "{alias} is already a routine"
            );
        }
    }

    #[test]
    fn the_declaration_lists_exactly_the_routines() {
        let tool = declaration();
        assert_eq!(tool["name"], "routine");
        let listed: Vec<&str> = tool["parameters"]["properties"]["name"]["enum"]
            .as_array()
            .unwrap()
            .iter()
            .map(|name| name.as_str().unwrap())
            .collect();
        let expected: Vec<&str> = ROUTINES.iter().map(|(name, _)| *name).collect();
        assert_eq!(listed, expected);
        assert_eq!(tool["parameters"]["required"], json!(["name"]));
        // The description names every routine, so the model sees each once in prose.
        let description = tool["description"].as_str().unwrap();
        for name in expected {
            assert!(description.contains(name), "{name}");
        }
    }

    #[test]
    fn an_unknown_name_is_reported_with_the_valid_ones_and_clipped() {
        let message = unknown(&"x".repeat(500));
        assert!(message.starts_with("UNKNOWN_ROUTINE"));
        assert!(message.contains("new_tab") && message.contains("open_address"));
        assert!(message.len() < 700, "{}", message.len());
    }
}

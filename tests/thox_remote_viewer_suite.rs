// SPDX-License-Identifier: MIT OR Apache-2.0
// Copyright (c) 2026 Thox.ai LLC
//
//! Remote desktop viewers on X11: who their input counts as.
//!
//! A ThoxMini desktop is only ever seen through a stream, so every person at it
//! arrives through the display server's viewer devices. These tests pin the
//! rule that decides whether such input is a person at the machine or external
//! input that may pause automation but can never approve a review card.

#![cfg(target_os = "linux")]

use deskdive::{
    config::AppConfig,
    control::RemoteViewerInput,
    desktop::{InputSource, x11::XInputSources},
};
use x11rb::protocol::xinput::{DeviceType, XIDeviceInfo};

fn device(id: u16, type_: DeviceType, name: &str) -> XIDeviceInfo {
    XIDeviceInfo {
        deviceid: id,
        type_,
        attachment: 2,
        enabled: true,
        name: name.as_bytes().to_vec(),
        classes: vec![],
    }
}

/// The device table TigerVNC 1.13 `Xvnc` reports (`xinput list`), plus one USB
/// mouse so a real local device is in the mix.
fn stream_display() -> Vec<XIDeviceInfo> {
    vec![
        device(2, DeviceType::MASTER_POINTER, "Virtual core pointer"),
        device(3, DeviceType::MASTER_KEYBOARD, "Virtual core keyboard"),
        device(4, DeviceType::SLAVE_POINTER, "Virtual core XTEST pointer"),
        device(5, DeviceType::SLAVE_KEYBOARD, "Virtual core XTEST keyboard"),
        device(6, DeviceType::SLAVE_POINTER, "TigerVNC pointer"),
        device(7, DeviceType::SLAVE_KEYBOARD, "TigerVNC keyboard"),
        device(21, DeviceType::SLAVE_POINTER, "USB mouse"),
    ]
}

#[test]
fn default_policy_keeps_viewer_input_physical() {
    let ids = XInputSources::from_devices_with(&stream_display(), RemoteViewerInput::Physical);
    assert_eq!(ids.classify(6), InputSource::Physical);
    assert_eq!(ids.classify(7), InputSource::Physical);
    assert!(
        ids.physical_pointer(6),
        "upstream behaviour: a viewer may approve"
    );
    assert_eq!(ids.classify(4), InputSource::Synthetic);
    assert_eq!(ids.classify(5), InputSource::Synthetic);
}

#[test]
fn external_policy_stops_viewer_approval_and_leaves_the_rest_alone() {
    let ids = XInputSources::from_devices_with(&stream_display(), RemoteViewerInput::External);
    assert_eq!(ids.classify(6), InputSource::ExternalInjected);
    assert_eq!(ids.classify(7), InputSource::ExternalInjected);
    assert!(
        !ids.physical_pointer(6),
        "a viewer click must not authorize a review card"
    );

    // Automation's own input stays synthetic, local hardware stays physical.
    assert_eq!(ids.classify(4), InputSource::Synthetic);
    assert_eq!(ids.classify(5), InputSource::Synthetic);
    assert_eq!(ids.classify(21), InputSource::Physical);
    assert!(ids.physical_pointer(21));
    // An ID the table never listed still counts as a person, as upstream.
    assert_eq!(ids.classify(255), InputSource::Physical);
    assert!(!ids.physical_pointer(255));
}

#[test]
fn viewer_devices_match_by_exact_name_and_slave_type() {
    let devices = vec![
        // Right name, wrong role: a keyboard cannot be the viewer pointer.
        device(10, DeviceType::SLAVE_KEYBOARD, "TigerVNC pointer"),
        device(11, DeviceType::SLAVE_POINTER, "TigerVNC keyboard"),
        // Masters are never event sources for raw events.
        device(12, DeviceType::MASTER_POINTER, "TigerVNC pointer"),
        // Near misses must not be swept in.
        device(13, DeviceType::SLAVE_POINTER, "NotTigerVNC pointer"),
        device(14, DeviceType::SLAVE_POINTER, "TigerVNC pointer 2"),
        device(15, DeviceType::SLAVE_POINTER, "tigervnc pointer"),
    ];
    let ids = XInputSources::from_devices_with(&devices, RemoteViewerInput::External);
    for source in 10..=15 {
        assert_eq!(
            ids.classify(source),
            InputSource::Physical,
            "device {source} is not a known viewer device"
        );
    }
}

#[test]
fn external_input_interrupts_only_when_the_owner_opted_in() {
    assert!(!InputSource::ExternalInjected.may_interrupt(false));
    assert!(InputSource::ExternalInjected.may_interrupt(true));
    assert!(InputSource::Physical.may_interrupt(false));
    assert!(!InputSource::Synthetic.may_interrupt(true));
}

#[test]
fn the_setting_parses_and_an_unchanged_config_serializes_as_before() {
    let default = AppConfig::from_toml_str("version = 1\n").unwrap();
    assert_eq!(
        default.control.x11_remote_viewer,
        RemoteViewerInput::Physical
    );
    let written = toml::to_string(&default.control).unwrap();
    assert!(
        !written.contains("x11_remote_viewer"),
        "the default must not appear in a saved config: {written}"
    );

    let external =
        AppConfig::from_toml_str("version = 1\n[control]\nx11_remote_viewer = \"external\"\n")
            .unwrap();
    assert_eq!(
        external.control.x11_remote_viewer,
        RemoteViewerInput::External
    );
    let written = toml::to_string(&external.control).unwrap();
    assert!(written.contains("x11_remote_viewer = \"external\""));

    let physical =
        AppConfig::from_toml_str("version = 1\n[control]\nx11_remote_viewer = \"physical\"\n")
            .unwrap();
    assert_eq!(
        physical.control.x11_remote_viewer,
        RemoteViewerInput::Physical
    );

    assert!(
        AppConfig::from_toml_str("version = 1\n[control]\nx11_remote_viewer = \"trusted\"\n")
            .is_err(),
        "an unknown policy must be a config error, not a silent default"
    );
}

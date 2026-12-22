use std::os::fd::{AsFd, OwnedFd};

use futures::stream;
use tokio::io::unix::AsyncFd;
use x11rb::protocol::{
    Event,
    xinput::{self, ConnectionExt as _, Device, DeviceType, EventMask, XIEventMask as Mask},
};

use super::*;
use crate::control::RemoteViewerInput;

pub(crate) const PILL_ATOM: &[u8] = b"_DESKDIVE_PILL";

/// Slave devices a remote desktop server creates for its viewers. Only servers
/// whose device names were observed on a live display are listed: TigerVNC
/// 1.13 `Xvnc` attaches exactly these two. Servers that inject through XTEST
/// (x11vnc, x0vncserver) are already synthetic and need no entry.
const REMOTE_VIEWER_POINTERS: [&[u8]; 1] = [b"TigerVNC pointer"];
const REMOTE_VIEWER_KEYBOARDS: [&[u8]; 1] = [b"TigerVNC keyboard"];

/// Process-wide, like the XTest text pacing: the event stream and the HUD each
/// query devices on their own connection and must agree. Seeded from
/// `DESKDIVE_X11_REMOTE_VIEWER=external` so a system profile can enforce it,
/// and only ever raised by config, so neither side can loosen the other.
static REMOTE_VIEWER_EXTERNAL: std::sync::LazyLock<std::sync::atomic::AtomicBool> =
    std::sync::LazyLock::new(|| {
        std::sync::atomic::AtomicBool::new(
            std::env::var("DESKDIVE_X11_REMOTE_VIEWER")
                .is_ok_and(|v| v.trim().eq_ignore_ascii_case("external")),
        )
    });

impl X11Desktop {
    /// Apply `[control] x11_remote_viewer`. `External` is sticky for the
    /// process: a later `Physical` cannot undo it.
    pub fn set_remote_viewer_input(policy: RemoteViewerInput) {
        if policy == RemoteViewerInput::External {
            REMOTE_VIEWER_EXTERNAL.store(true, std::sync::atomic::Ordering::Relaxed);
        }
    }

    /// The policy new device queries use.
    pub fn remote_viewer_input() -> RemoteViewerInput {
        if REMOTE_VIEWER_EXTERNAL.load(std::sync::atomic::Ordering::Relaxed) {
            RemoteViewerInput::External
        } else {
            RemoteViewerInput::Physical
        }
    }

    /// Names of the enabled remote-viewer devices on the current display, for
    /// diagnostics. Empty when the display has none or cannot be queried.
    pub fn remote_viewer_devices() -> Vec<String> {
        let Ok((conn, _)) = x11rb::connect(None) else {
            return Vec::new();
        };
        let Ok(reply) = conn
            .xinput_xi_query_device(Device::ALL)
            .map_err(|e| e.to_string())
            .and_then(|cookie| cookie.reply().map_err(|e| e.to_string()))
        else {
            return Vec::new();
        };
        reply
            .infos
            .iter()
            .filter(|d| d.enabled && is_remote_viewer(d))
            .map(|d| String::from_utf8_lossy(&d.name).into_owned())
            .collect()
    }
}

fn is_remote_viewer(device: &xinput::XIDeviceInfo) -> bool {
    let named = |names: &[&[u8]]| names.iter().any(|name| device.name == *name);
    (device.type_ == DeviceType::SLAVE_POINTER && named(&REMOTE_VIEWER_POINTERS))
        || (device.type_ == DeviceType::SLAVE_KEYBOARD && named(&REMOTE_VIEWER_KEYBOARDS))
}

/// Raw events carry a master deviceid and, from XI 2.1, the actual sourceid.
/// Only XTEST slave devices are synthetic. Unknown IDs count as human input.
/// Remote-viewer devices count as human input too unless the process runs with
/// [`RemoteViewerInput::External`].
pub struct XInputSources {
    synthetic: Vec<u16>,
    external: Vec<u16>,
    pointers: Vec<u16>,
}

impl XInputSources {
    pub fn from_devices(devices: &[xinput::XIDeviceInfo]) -> Self {
        Self::from_devices_with(devices, X11Desktop::remote_viewer_input())
    }

    /// Classify with an explicit remote-viewer policy instead of the
    /// process-wide one.
    pub fn from_devices_with(
        devices: &[xinput::XIDeviceInfo],
        remote_viewer: RemoteViewerInput,
    ) -> Self {
        Self {
            pointers: devices
                .iter()
                .filter(|d| d.enabled && d.type_ == DeviceType::SLAVE_POINTER)
                .map(|d| d.deviceid)
                .collect(),
            synthetic: devices
                .iter()
                .filter(|d| {
                    (d.type_ == DeviceType::SLAVE_POINTER && d.name.ends_with(b" XTEST pointer"))
                        || (d.type_ == DeviceType::SLAVE_KEYBOARD
                            && d.name.ends_with(b" XTEST keyboard"))
                })
                .map(|d| d.deviceid)
                .collect(),
            external: if remote_viewer == RemoteViewerInput::External {
                devices
                    .iter()
                    .filter(|d| is_remote_viewer(d))
                    .map(|d| d.deviceid)
                    .collect()
            } else {
                Vec::new()
            },
        }
    }

    pub fn classify(&self, sourceid: u16) -> InputSource {
        if self.synthetic.contains(&sourceid) {
            InputSource::Synthetic
        } else if self.external.contains(&sourceid) {
            // May pause automation when the owner opted in. Never approves:
            // `physical_pointer` below requires `Physical`.
            InputSource::ExternalInjected
        } else {
            InputSource::Physical
        }
    }

    // Unknown sources still cause takeover, but cannot authorize a review.
    pub fn physical_pointer(&self, sourceid: u16) -> bool {
        self.pointers.contains(&sourceid) && self.classify(sourceid) == InputSource::Physical
    }

    #[cfg(test)]
    pub(crate) fn allow_source_for_test(&mut self, sourceid: u16) {
        self.synthetic.retain(|&id| id != sourceid);
        self.external.retain(|&id| id != sourceid);
        if !self.pointers.contains(&sourceid) {
            self.pointers.push(sourceid);
        }
    }

    pub(crate) fn query(conn: &RustConnection) -> XResult<Self> {
        let version = conn.xinput_xi_query_version(2, 1)?.reply()?;
        if (version.major_version, version.minor_version) < (2, 1) {
            return Err("XI 2.1".into());
        }
        Self::devices(conn)
    }

    pub(crate) fn devices(conn: &RustConnection) -> XResult<Self> {
        Ok(Self::from_devices(
            &conn.xinput_xi_query_device(Device::ALL)?.reply()?.infos,
        ))
    }
}

struct Subscription {
    conn: RustConnection,
    root: Window,
    sources: XInputSources,
    escape: u8,
    pill_atom: u32,
}

impl Subscription {
    fn open() -> XResult<Self> {
        let (conn, screen) = x11rb::connect(None)?;
        let root = conn.setup().roots[screen].root;
        let sources = XInputSources::query(&conn)?;
        let escape = keyboard::escape(&conn)?;
        let pill_atom = conn.intern_atom(false, PILL_ATOM)?.reply()?.atom;
        conn.xinput_xi_select_events(
            root,
            &[
                EventMask {
                    deviceid: Device::ALL_MASTER.into(),
                    mask: vec![
                        Mask::RAW_MOTION
                            | Mask::RAW_BUTTON_PRESS
                            | Mask::RAW_BUTTON_RELEASE
                            | Mask::RAW_KEY_PRESS
                            | Mask::RAW_KEY_RELEASE,
                    ],
                },
                EventMask {
                    deviceid: Device::ALL.into(),
                    mask: vec![Mask::HIERARCHY],
                },
            ],
        )?
        .check()?;
        Ok(Self {
            conn,
            root,
            sources,
            escape,
            pill_atom,
        })
    }

    fn on_overlay(&self) -> XResult<bool> {
        let child = self.conn.query_pointer(self.root)?.reply()?.child;
        if child == x11rb::NONE {
            return Ok(false);
        }
        Ok(self
            .conn
            .get_property(false, child, self.pill_atom, AtomEnum::CARDINAL, 0, 1)?
            .reply()?
            .value32()
            .and_then(|mut values| values.next())
            == Some(1))
    }

    fn convert(&mut self, event: Event) -> XResult<Option<InputEvent>> {
        let pressed = matches!(
            &event,
            Event::XinputRawButtonPress(_) | Event::XinputRawKeyPress(_)
        );
        let (sourceid, server_ms, kind) = match event {
            Event::XinputHierarchy(_) => {
                self.sources = XInputSources::devices(&self.conn)?;
                return Ok(None);
            }
            Event::MappingNotify(_) => {
                self.escape = keyboard::escape(&self.conn)?;
                return Ok(None);
            }
            Event::XinputRawKeyPress(e) | Event::XinputRawKeyRelease(e) => {
                // Holding Escape must not count as multiple emergency taps.
                if pressed && e.flags.contains(xinput::KeyEventFlags::KEY_REPEAT) {
                    return Ok(None);
                }
                // Report key activity without collecting text from other apps.
                let key = if e.detail == u32::from(self.escape) {
                    "Escape"
                } else {
                    "Key"
                };
                (
                    e.sourceid,
                    e.time,
                    InputKind::Key {
                        key: key.into(),
                        pressed,
                    },
                )
            }
            Event::XinputRawMotion(e) => {
                let (dx, dy) =
                    displacement(e.valuator_mask.first().copied().unwrap_or(0), &e.axisvalues);
                if dx == 0.0 && dy == 0.0 {
                    return Ok(None);
                }
                (e.sourceid, e.time, InputKind::Motion { dx, dy })
            }
            Event::XinputRawButtonPress(e) | Event::XinputRawButtonRelease(e) => {
                let kind = match e.detail {
                    4 | 5 if pressed => InputKind::Scroll {
                        delta: if e.detail == 4 { 1 } else { -1 },
                    },
                    1..=3 => InputKind::Button {
                        button: match e.detail {
                            1 => MouseButton::Left,
                            2 => MouseButton::Middle,
                            _ => MouseButton::Right,
                        },
                        pressed,
                        on_overlay: self.on_overlay().unwrap_or(false),
                    },
                    _ => return Ok(None),
                };
                (e.sourceid, e.time, kind)
            }
            _ => return Ok(None),
        };
        Ok(Some(InputEvent {
            source: self.sources.classify(sourceid),
            at: Instant::now(),
            server_time_ms: Some(server_ms),
            kind,
        }))
    }

    async fn next(&mut self, fd: &AsyncFd<OwnedFd>) -> XResult<InputEvent> {
        loop {
            while let Some(e) = self.conn.poll_for_event()? {
                if let Some(event) = self.convert(e)? {
                    return Ok(event);
                }
            }
            fd.readable().await?.clear_ready();
        }
    }
}

// XI valuators are sparse. On a Y-only update axisvalues[0] is Y.
fn displacement(mask: u32, values: &[xinput::Fp3232]) -> (f64, f64) {
    let mut values = values
        .iter()
        .map(|v| f64::from(v.integral) + f64::from(v.frac) / 4294967296.0);
    let mut axis = |bit: u32| {
        if mask & bit != 0 {
            values.next().unwrap_or(0.0)
        } else {
            0.0
        }
    };
    (axis(1), axis(2))
}

pub(super) fn subscribe() -> BoxStream<'static, Result<InputEvent, DesktopError>> {
    // Install the XI selection before returning, even if the caller applies an
    // action before its first poll. Dropping the stream closes the connection.
    let sub = match Subscription::open() {
        Ok(sub) => sub,
        Err(error) => {
            return Box::pin(stream::once(async move {
                Err(DesktopError::Unavailable(error.to_string()))
            }));
        }
    };
    Box::pin(stream::try_unfold(
        (sub, None),
        |(mut sub, fd)| async move {
            let fd = match fd {
                Some(fd) => fd,
                None => {
                    let fd = sub
                        .conn
                        .stream()
                        .as_fd()
                        .try_clone_to_owned()
                        .map_err(backend)?;
                    // SAFETY: AsyncFd owns this dedicated duplicate for its entire lifetime.
                    unsafe { AsyncFd::register(fd) }.map_err(backend)?
                }
            };
            let event = sub.next(&fd).await.map_err(backend)?;
            Ok(Some((event, (sub, Some(fd)))))
        },
    ))
}

#[cfg(test)]
mod tests {
    use super::*;
    #[tokio::test(start_paused = true)]
    async fn a_drifting_server_never_moves_takeover_into_the_future() {
        if std::env::var_os("DISPLAY").is_none() {
            return;
        }
        let mut subscription = Subscription::open().unwrap();
        for time in [42, 90_042, 90_392, u32::MAX - 100, 249] {
            let press = xinput::RawKeyPressEvent {
                time,
                detail: u32::from(subscription.escape),
                ..Default::default()
            };
            let event = subscription
                .convert(Event::XinputRawKeyPress(press))
                .unwrap()
                .unwrap();
            assert_eq!(event.at, Instant::now());
            assert_eq!(event.server_time_ms, Some(time));
        }
    }

    #[test]
    fn raw_axes_follow_mask_and_signed_fixed_point() {
        let raw = [xinput::Fp3232 {
            integral: -2,
            frac: 1 << 31,
        }];
        assert_eq!(displacement(2, &raw), (0.0, -1.5));
        assert_eq!(displacement(1, &raw), (-1.5, 0.0));
        assert_eq!(displacement(4, &raw), (0.0, 0.0));
    }
}

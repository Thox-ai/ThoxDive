//! Writes real HUD frames as PNG files for docs/previews. Set THOX_PREVIEW_DIR to
//! an existing directory to run it; without it the test is skipped. The frames
//! come from the same renderer the desktop overlay uses, composited over a flat mid-grey in place of a desktop.

use thoxdive::{config::HudStyle, desktop::Rect, overlay::*};

fn scene(pill: PillState) -> Scene {
    Scene {
        revision: 1,
        bounds: Rect {
            x: 0,
            y: 0,
            width: 960,
            height: 600,
        },
        shapes: vec![],
        pill,
    }
}

/// Composite a premultiplied frame over the TXF canvas and write a PNG.
fn save(frame: &tiny_skia::Pixmap, path: std::path::PathBuf) {
    let mut out = image::RgbImage::new(frame.width(), frame.height());
    for (i, p) in frame.pixels().iter().enumerate() {
        let under = 255 - u16::from(p.alpha());
        let mix = |c: u8| (u16::from(c) + 58 * under / 255) as u8;
        out.put_pixel(
            i as u32 % frame.width(),
            i as u32 / frame.width(),
            image::Rgb([mix(p.red()), mix(p.green()), mix(p.blue())]),
        );
    }
    out.save(path).unwrap();
}

fn card(title: &str) -> TrustedPresentation {
    TrustedPresentation::AgentPermission {
        presentation_id: 9,
        uplink_name: "ThoxBare".into(),
        request: thoxdive::daemon::AgentPermissionRequest {
            job_ref: thoxdive::daemon::JobRef(uuid::Uuid::new_v4()),
            request_id: "request".into(),
            title: title.into(),
            allow_once: Some("run".into()),
            reject_once: Some("cancel".into()),
        },
    }
}

#[tokio::test(start_paused = true)]
async fn write_hud_previews() {
    let Ok(dir) = std::env::var("THOX_PREVIEW_DIR") else {
        eprintln!("skipped: THOX_PREVIEW_DIR is not set");
        return;
    };
    let dir = std::path::Path::new(&dir);
    for (name, style) in [
        ("pill", HudStyle::default()),
        ("companion", HudStyle::Companion),
    ] {
        for (state, pill) in [
            ("ready", PillState::Ready),
            ("listening", PillState::Listening),
            ("running", PillState::Running),
            ("paused", PillState::Paused),
        ] {
            let hud = FakeOverlay::with_options(HudOptions {
                style,
                ..Default::default()
            });
            hud.present_hud(scene(pill), HudContext::default())
                .await
                .unwrap();
            let frame = hud.render().unwrap().unwrap();
            save(&frame.pill, dir.join(format!("{name}-{state}.png")));
        }
    }
    for (name, title) in [
        ("card-run", "Run: 'cargo test --quiet 2>&1 | tail -5'"),
        (
            "card-send",
            "Send: 'Exit 0\\ntest result: ok. 6 passed; 0 failed'",
        ),
    ] {
        // One frame at the default size and one at twice the size for print and social use.
        for (suffix, scale) in [("", None), ("@2x", Some(2.0))] {
            let hud = FakeOverlay::with_options(HudOptions {
                scale,
                ..Default::default()
            });
            hud.present_trusted(
                scene(PillState::Running),
                HudContext::default(),
                card(title),
            )
            .await
            .unwrap();
            let frame = hud.render().unwrap().unwrap();
            save(&frame.pill, dir.join(format!("{name}{suffix}.png")));
        }
    }
}

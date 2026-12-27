//! Render fixture states using the live panel and pill renderers, without
//! opening a desktop, asking for permissions or sending model requests.
use std::{error::Error, path::Path};

use cosmic_text::FontSystem;
use thoxdive::{
    control::{ExecutionMode, SessionState},
    desktop::Rect,
    i18n::Locale,
    overlay::{
        FakeOverlay, Overlay, PillState, Scene,
        panel::{self, QuickPanel},
    },
};
use tiny_skia::Pixmap;

fn export(image: &Pixmap, path: &Path) -> Result<(), Box<dyn Error>> {
    let rgba: Vec<u8> = image
        .pixels()
        .iter()
        .flat_map(|p| {
            let p = p.demultiply();
            [p.red(), p.green(), p.blue(), p.alpha()]
        })
        .collect();
    image::save_buffer(
        path,
        &rgba,
        image.width(),
        image.height(),
        image::ColorType::Rgba8,
    )?;
    Ok(())
}

#[tokio::main(flavor = "current_thread")]
async fn main() -> Result<(), Box<dyn Error>> {
    let out = std::env::args_os()
        .nth(1)
        .ok_or("Supply a new directory for the previews")?;
    let out = Path::new(&out);
    std::fs::create_dir(out)?;
    let screen = Rect {
        x: 0,
        y: 0,
        width: 2560,
        height: 1800,
    };
    let anchor = Rect {
        x: 1042,
        y: 24,
        width: 476,
        height: 88,
    };
    let mut fonts = FontSystem::new();
    let mut panel = QuickPanel::default();
    panel.settings.mode = ExecutionMode::StepConfirm;
    let hud = FakeOverlay::new();
    for (name, state, pill) in [
        ("no-session", None, None),
        ("ready", Some(SessionState::Ready), Some(PillState::Ready)),
        ("review", Some(SessionState::Reviewing), None),
        (
            "running",
            Some(SessionState::Running),
            Some(PillState::Running),
        ),
        (
            "paused",
            Some(SessionState::Paused),
            Some(PillState::Paused),
        ),
        (
            "stopped",
            Some(SessionState::Terminated),
            Some(PillState::Terminated),
        ),
    ] {
        panel.session_state = state;
        panel.active_route = state.map(|_| "ThoxQwen3.8-2B-Reason".into());
        let view = panel::render(&panel, Locale::En, anchor, screen, 2., &mut fonts)?;
        export(&view.pixels, &out.join(format!("panel-{name}.png")))?;
        if let Some(pill) = pill {
            hud.present(Scene {
                revision: 1,
                bounds: screen,
                shapes: vec![],
                pill,
            })
            .await?;
            let frame = hud.render()?.ok_or("Missing preview")?;
            export(&frame.pill, &out.join(format!("pill-{name}.png")))?;
        }
    }
    Ok(())
}

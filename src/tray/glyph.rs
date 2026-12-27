//! ThoxDive's open D and pointer, in the product mark's 32-unit viewBox.
use tiny_skia::{FillRule, LineJoin, Paint, PathBuilder, Pixmap, Stroke, Transform};

/// Use a single gray level for system-tinted templates and neutral HUD states.
/// Unmasked tray icons have their own keyline for both light and dark taskbars.
pub(crate) fn draw(dst: &mut Pixmap, x: f32, y: f32, side: f32, monochrome: Option<u8>) {
    let scale = side / 32.;
    let transform = Transform::from_row(scale, 0., 0., scale, x, y);
    // At 16 px, thicken the spine and keep the open ends clear of the cursor.
    let tiny = ((24. - side) / 8.).clamp(0., 1.);
    let inner = 7. + 0.75 * tiny;
    let mut frame = PathBuilder::new();
    frame.move_to(3., 3.);
    frame.line_to(15., 3.);
    frame.cubic_to(23., 3., 29., 8.4, 29., 16.);
    frame.quad_to(29., 18.3, 28., 21. - tiny);
    frame.line_to(24.5, 18.8 - tiny);
    frame.quad_to(25., 17.4, 25., 16.);
    frame.cubic_to(25., 10.5, 21., inner, 15., inner);
    frame.line_to(inner, inner);
    frame.line_to(inner, 32. - inner);
    frame.line_to(15. - tiny, 32. - inner);
    frame.line_to(16.5 - tiny, 29.);
    frame.line_to(3., 29.);
    frame.close();
    let frame = frame.finish().unwrap();

    let mut cursor = PathBuilder::new();
    cursor.move_to(14. - tiny, 14. - tiny);
    cursor.line_to(26., 20.5);
    cursor.line_to(22.3, 21.6);
    cursor.line_to(27.2, 28.);
    cursor.line_to(24., 30.2);
    cursor.line_to(19.1, 23.8);
    cursor.line_to(16.9, 27.);
    cursor.close();
    let cursor = cursor.finish().unwrap();

    let mut paint = Paint::default();
    if let Some(ink) = monochrome {
        paint.set_color_rgba8(ink, ink, ink, 255);
    } else {
        let rim = Stroke {
            width: 2. + 0.5 * tiny,
            line_join: LineJoin::Round,
            ..Stroke::default()
        };
        paint.set_color_rgba8(10, 10, 10, 255);
        for path in [&frame, &cursor] {
            dst.stroke_path(path, &paint, &rim, transform, None);
        }
        paint.set_color_rgba8(250, 250, 250, 255);
    }
    dst.fill_path(&frame, &paint, FillRule::Winding, transform, None);
    if monochrome.is_none() {
        paint.set_color_rgba8(5, 164, 81, 255);
    }
    dst.fill_path(&cursor, &paint, FillRule::Winding, transform, None);
}

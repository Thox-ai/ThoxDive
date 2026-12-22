// SPDX-License-Identifier: MIT
//! THOX.ai ThoxMini Desk Edition. One passive observation over an anonymous pipe.
//! The helper never starts a daemon, enables input or creates a model connection.
#[cfg(not(target_os = "linux"))]
fn main() {
    eprintln!("ThoxMini Desk requires Linux X11");
    std::process::exit(1);
}

#[cfg(target_os = "linux")]
#[tokio::main(flavor = "current_thread")]
async fn main() -> std::process::ExitCode {
    match mini::run().await {
        Ok(()) => std::process::ExitCode::SUCCESS,
        Err(message) => {
            eprintln!("{message}");
            std::process::ExitCode::FAILURE
        }
    }
}

#[cfg(target_os = "linux")]
mod mini {
    use base64::{Engine, engine::general_purpose::STANDARD};
    use clap::{Parser, Subcommand};
    use deskdive::desktop::{CaptureRequest, DesktopBackend, X11Desktop};
    use image::{
        ImageEncoder, ImageFormat, RgbImage,
        codecs::{jpeg::JpegEncoder, png::PngEncoder},
    };
    use serde_json::{Value, json};
    use std::{
        env,
        io::{self, IsTerminal, Read, Write},
    };

    const BUDGET: u64 = 1920 * 1080;
    const MAX_ENCODED: usize = 1 << 20;
    const SIZE: (u32, u32) = (1024, 640);
    const DISPLAY_ERROR: &str = "Use one local X11 display at 1920 × 1080 or below.";
    type Result<T> = std::result::Result<T, &'static str>;

    #[derive(Parser)]
    #[command(version, about = "ThoxMini Desk Edition | Passive X11 frame helper")]
    struct Args {
        #[command(subcommand)]
        command: Command,
    }

    #[derive(Subcommand)]
    enum Command {
        /// Check the local display without reading pixels.
        Check,
        /// Write a single bounded JPEG and its preview to a pipe.
        Capture,
        /// Crop the previous JPEG from stdin. No new screen access.
        Crop {
            x: u32,
            y: u32,
            width: u32,
            height: u32,
        },
    }

    fn local_display(display: &str) -> bool {
        let Some(n) = display
            .strip_prefix(':')
            .or_else(|| display.strip_prefix("127.0.0.1:"))
        else {
            return false;
        };
        let n = n.strip_suffix(".0").unwrap_or(n);
        !n.is_empty() && n.bytes().all(|b| b.is_ascii_digit()) && n.parse::<u16>().is_ok()
    }

    fn encode(frame: &RgbImage) -> Result<Value> {
        let mut bytes = Vec::new();
        JpegEncoder::new_with_quality(&mut bytes, 87)
            .encode_image(frame)
            .map_err(|_| "Cannot encode frame.")?;
        let image = STANDARD.encode(&bytes);
        if image.len() > MAX_ENCODED {
            return Err("Frame too large. Reduce the display resolution.");
        }
        // Decode the actual outgoing bytes so preview and model see the same crop.
        let view = image::load_from_memory_with_format(&bytes, ImageFormat::Jpeg)
            .map_err(|_| "Invalid encoded frame.")?
            .into_rgb8();
        let preview = if view.width() > 600 || view.height() > 376 {
            image::DynamicImage::ImageRgb8(view)
                .thumbnail(600, 376)
                .into_rgb8()
        } else {
            view
        };
        let mut png = Vec::new();
        PngEncoder::new(&mut png)
            .write_image(
                preview.as_raw(),
                preview.width(),
                preview.height(),
                image::ExtendedColorType::Rgb8,
            )
            .map_err(|_| "Cannot display preview.")?;
        Ok(json!({"image": image, "preview":STANDARD.encode(png),
            "width":frame.width(),"height":frame.height()}))
    }

    fn crop(data: &[u8], x: u32, y: u32, width: u32, height: u32) -> Result<Value> {
        const BAD: &str = "Invalid selection. Choose an area within the preview.";
        if data.len() > MAX_ENCODED || width < 16 || height < 16 {
            return Err(BAD);
        }
        let jpeg = STANDARD.decode(data).map_err(|_| BAD)?;
        let mut reader = image::ImageReader::with_format(io::Cursor::new(jpeg), ImageFormat::Jpeg);
        let mut limits = image::Limits::default();
        limits.max_image_width = Some(SIZE.0);
        limits.max_image_height = Some(SIZE.1);
        limits.max_alloc = Some(16 << 20);
        reader.limits(limits);
        let pixels = reader.decode().map_err(|_| BAD)?.into_rgb8();
        if x.checked_add(width).is_none_or(|n| n > pixels.width())
            || y.checked_add(height).is_none_or(|n| n > pixels.height())
        {
            return Err(BAD);
        }
        encode(&image::imageops::crop_imm(&pixels, x, y, width, height).to_image())
    }

    pub async fn run() -> Result<()> {
        let command = Args::parse().command;
        if !matches!(command, Command::Check) && io::stdout().is_terminal() {
            return Err("Use the ThoxMini Desk window to review a frame.");
        }
        let result = if let Command::Crop {
            x,
            y,
            width,
            height,
        } = command
        {
            let mut input = Vec::new();
            io::stdin()
                .take(MAX_ENCODED as u64 + 1)
                .read_to_end(&mut input)
                .map_err(|_| "Cannot read frame.")?;
            crop(&input, x, y, width, height)?
        } else {
            if !local_display(&env::var("DISPLAY").unwrap_or_default())
                || env::var("XDG_SESSION_TYPE").is_ok_and(|t| !t.is_empty() && t != "x11")
                || env::var_os("WAYLAND_DISPLAY").is_some()
            {
                return Err(DISPLAY_ERROR);
            }
            let desktop = X11Desktop::single_display(BUDGET).map_err(|_| DISPLAY_ERROR)?;
            let geometry = desktop.single_display_bounds().map_err(|_| DISPLAY_ERROR)?;
            if matches!(command, Command::Check) {
                json!({"backend":"x11","width":geometry.width,"height":geometry.height,
                    "capture":false,"automation":false,"inference":false})
            } else {
                let observed = desktop
                    .observe_passive(CaptureRequest {
                        max_size: Some(SIZE),
                        monitor_id: None,
                    })
                    .await
                    .map_err(|_| "Capture unavailable. Check the X11 session and try again.")?;
                if observed.bounds != geometry || observed.monitors.len() != 1 {
                    return Err(DISPLAY_ERROR);
                }
                let frame = image::DynamicImage::ImageRgba8(std::sync::Arc::unwrap_or_clone(
                    observed.frame,
                ))
                .into_rgb8();
                encode(&frame)?
            }
        };
        let mut out = io::stdout().lock();
        serde_json::to_writer(&mut out, &result).map_err(|_| "Preview pipe closed.")?;
        writeln!(out).map_err(|_| "Preview pipe closed.")
    }

    #[cfg(test)]
    mod tests {
        use super::*;

        #[test]
        fn accepts_only_local_display() {
            for v in [":0", ":100.0", "127.0.0.1:6000"] {
                assert!(local_display(v));
            }
            for v in [
                "",
                ":",
                ":0/1",
                ":-1",
                "user:0",
                "192.168.0.1:0",
                "192.0.2.1:0",
            ] {
                assert!(!local_display(v));
            }
        }
        #[test]
        fn crop_keeps_selected_pixels_only() {
            let source = RgbImage::from_fn(640, 400, |x, _| {
                if x < 320 {
                    image::Rgb([255, 0, 0])
                } else {
                    image::Rgb([0, 200, 0])
                }
            });
            let data = encode(&source).unwrap();
            let out = crop(
                data["image"].as_str().unwrap().as_bytes(),
                336,
                20,
                240,
                200,
            )
            .unwrap();
            for key in ["image", "preview"] {
                let pixels =
                    image::load_from_memory(&STANDARD.decode(out[key].as_str().unwrap()).unwrap())
                        .unwrap()
                        .into_rgb8();
                assert_eq!(pixels.dimensions(), (240, 200));
                assert!(pixels.pixels().all(|p| p[0] < 10 && p[1] > 180));
            }
            assert_eq!(out.as_object().unwrap().len(), 4);
        }
        #[test]
        fn invalid_crops_fail() {
            let encoded = encode(&RgbImage::new(400, 300)).unwrap();
            let data = encoded["image"].as_str().unwrap().as_bytes();
            for (x, y, w, h) in [
                (0, 0, 0, 3),
                (395, 0, 20, 20),
                (0, u32::MAX, 100, 100),
                (0, 1, 20, 300),
            ] {
                assert!(crop(data, x, y, w, h).is_err());
            }
            assert!(crop(b"invalid", 0, 0, 90, 90).is_err());
            assert!(crop(&vec![b'0'; MAX_ENCODED + 1], 0, 0, 40, 40).is_err());
        }
    }
}

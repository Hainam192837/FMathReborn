//! The window: where it was last time, what it may show, and how it closes without losing a draft.

use std::{
    sync::{
        Arc,
        atomic::{AtomicBool, Ordering},
    },
    thread,
    time::Duration,
};

use serde::{Deserialize, Serialize};
use tauri::{
    AppHandle, Theme, Url, WebviewUrl, WebviewWindow, WebviewWindowBuilder, WindowEvent, webview::NewWindowResponse,
    window::Color,
};

use crate::store::Store;

const FILE: &str = "window.json";

#[derive(Clone, Copy, Deserialize, Serialize)]
struct Memory {
    width: f64,
    height: f64,
    maximized: bool,
    dark: bool,
}

impl Default for Memory {
    fn default() -> Self {
        Self { width: 1280.0, height: 800.0, maximized: false, dark: false }
    }
}

/// The colour behind the page, seen for a moment before the page is drawn.
fn background(dark: bool) -> Color {
    if dark { Color(9, 13, 31, 255) } else { Color(238, 241, 250, 255) }
}

/// Only the pages inside the program. Links to other places open in the browser instead.
fn is_own(url: &Url) -> bool {
    matches!(url.scheme(), "tauri" | "about") || url.host_str() == Some("tauri.localhost")
}

pub fn open(app: &AppHandle, store: Arc<Store>) -> tauri::Result<()> {
    let memory: Memory = store.read(FILE).unwrap_or_default();
    let window = WebviewWindowBuilder::new(app, "main", WebviewUrl::App("index.html".into()))
        .title("FMath Code")
        .inner_size(memory.width.clamp(900.0, 6000.0), memory.height.clamp(560.0, 4000.0))
        .min_inner_size(900.0, 560.0)
        .maximized(memory.maximized)
        .center()
        .theme(Some(if memory.dark { Theme::Dark } else { Theme::Light }))
        .background_color(background(memory.dark))
        .data_directory(store.browser())
        .on_navigation(is_own)
        .on_new_window(|_, _| NewWindowResponse::Deny)
        // Files dropped on the page are read by the page
        .disable_drag_drop_handler()
        .build()?;

    #[cfg(feature = "driver")]
    crate::driver::listen(window.clone());

    let (closing, main, memories) = (AtomicBool::new(false), window.clone(), store.clone());
    window.on_window_event(move |event| {
        let WindowEvent::CloseRequested { api, .. } = event else { return };
        remember(&main, &memories);
        if closing.swap(true, Ordering::Relaxed) {
            return;
        }
        // The page saves the drafts and calls `quit`. If it hangs, the window closes all the same.
        api.prevent_close();
        let _ = main.eval("window.dispatchEvent(new Event('fmath-close'))");
        let main = main.clone();
        thread::spawn(move || {
            thread::sleep(Duration::from_secs(2));
            let _ = main.destroy();
        });
    });

    thread::spawn(move || {
        loop {
            thread::sleep(Duration::from_millis(400));
            if store.answer_knock() {
                let _ = window.unminimize();
                let _ = window.set_focus();
            }
        }
    });
    Ok(())
}

fn remember(window: &WebviewWindow, store: &Store) {
    let mut memory: Memory = store.read(FILE).unwrap_or_default();
    memory.maximized = window.is_maximized().unwrap_or(false);
    if !memory.maximized
        && !window.is_fullscreen().unwrap_or(false)
        && let (Ok(size), Ok(scale)) = (window.inner_size(), window.scale_factor())
    {
        let size = size.to_logical::<f64>(scale);
        (memory.width, memory.height) = (size.width, size.height);
    }
    let _ = store.write(FILE, &memory);
}

pub fn set_dark(window: &WebviewWindow, store: &Store, dark: bool) {
    let _ = window.set_theme(Some(if dark { Theme::Dark } else { Theme::Light }));
    let _ = window.set_background_color(Some(background(dark)));
    let memory: Memory = store.read(FILE).unwrap_or_default();
    if memory.dark != dark {
        let _ = store.write(FILE, &Memory { dark, ..memory });
    }
}

//! What each operating system does in its own way: links, file dialogs and the start.

use std::{
    fs,
    path::{Path, PathBuf},
    pin::Pin,
};

use rfd::{AsyncFileDialog, FileHandle};
use serde::Serialize;
use tauri::{Manager, Url, WebviewWindow};

const LARGEST_SOURCE: u64 = 1 << 20;
#[cfg(not(target_os = "macos"))]
const SOURCES: [&str; 14] = ["cpp", "cc", "cxx", "c", "h", "py", "pas", "pp", "java", "go", "rs", "kt", "txt", "inp"];

#[derive(Serialize)]
pub struct SourceFile {
    name: String,
    text: String,
}

type Answer = Pin<Box<dyn Future<Output = Option<FileHandle>> + Send>>;

/// Dialogs have to be made by the main thread, and waited for by another.
async fn ask(
    window: &WebviewWindow,
    show: impl FnOnce(AsyncFileDialog) -> Answer + Send + 'static,
) -> Result<Option<PathBuf>, String> {
    let (sender, receiver) = std::sync::mpsc::channel();
    let parent = window.clone();
    window
        .app_handle()
        .run_on_main_thread(move || {
            let answer = show(AsyncFileDialog::new().set_parent(&parent));
            std::thread::spawn(move || drop(sender.send(tauri::async_runtime::block_on(answer))));
        })
        .map_err(|error| error.to_string())?;
    let file = super::aside(move || receiver.recv().ok().flatten()).await?;
    Ok(file.map(|file| file.path().to_path_buf()))
}

pub async fn open_source(window: &WebviewWindow) -> Result<Option<SourceFile>, String> {
    let path = ask(window, |dialog| {
        let dialog = dialog.set_title("Mở file code");
        // The dialog of macOS has no list of filters: it would only refuse the other files
        #[cfg(not(target_os = "macos"))]
        let dialog = dialog.add_filter("Mã nguồn", &SOURCES).add_filter("Mọi file", &["*"]);
        Box::pin(dialog.pick_file())
    })
    .await?;
    path.map(|path| read_source(&path)).transpose()
}

fn read_source(path: &Path) -> Result<SourceFile, String> {
    let too_large = fs::metadata(path).map_err(|error| error.to_string())?.len() > LARGEST_SOURCE;
    if too_large {
        return Err("too_large".into());
    }
    let bytes = fs::read(path).map_err(|error| error.to_string())?;
    let text = String::from_utf8_lossy(bytes.strip_prefix(b"\xef\xbb\xbf").unwrap_or(&bytes)).replace("\r\n", "\n");
    let name = path.file_name().map_or_else(String::new, |name| name.to_string_lossy().into_owned());
    Ok(SourceFile { name, text })
}

pub async fn save_source(window: &WebviewWindow, name: &str, text: &str) -> Result<bool, String> {
    let name: String =
        name.chars().map(|c| if c.is_control() || "/\\:*?\"<>|".contains(c) { '_' } else { c }).take(100).collect();
    let path = ask(window, move |dialog| Box::pin(dialog.set_title("Lưu file code").set_file_name(name).save_file()));
    match path.await? {
        Some(path) => fs::write(path, text).map(|()| true).map_err(|error| error.to_string()),
        None => Ok(false),
    }
}

pub async fn pick_program(window: &WebviewWindow) -> Result<Option<PathBuf>, String> {
    ask(window, |dialog| {
        let dialog = dialog.set_title("Chọn trình biên dịch");
        #[cfg(windows)]
        let dialog = dialog.add_filter("Chương trình", &["exe"]);
        Box::pin(dialog.pick_file())
    })
    .await
}

/// Opens a page in the person's browser. Nothing but web pages: the address may come from a problem statement.
pub fn open_link(address: &str, server: &str) -> Result<(), String> {
    let url = Url::parse(address).map_err(|error| error.to_string())?;
    if url.scheme() != "https" && !address.starts_with(&format!("{server}/")) {
        return Err("not a web page".into());
    }
    open_in_browser(url.as_str())
}

#[cfg(not(windows))]
fn open_in_browser(address: &str) -> Result<(), String> {
    let program = if cfg!(target_os = "macos") { "/usr/bin/open" } else { "xdg-open" };
    let mut opener = std::process::Command::new(program).arg(address).spawn().map_err(|error| error.to_string())?;
    std::thread::spawn(move || opener.wait());
    Ok(())
}

#[cfg(windows)]
fn open_in_browser(address: &str) -> Result<(), String> {
    use std::ptr::{null, null_mut};

    use windows_sys::Win32::UI::{Shell::ShellExecuteW, WindowsAndMessaging::SW_SHOWNORMAL};

    let wide = |text: &str| text.encode_utf16().chain([0]).collect::<Vec<u16>>();
    let (verb, address) = (wide("open"), wide(address));
    // SAFETY: both texts end with a zero and live through the call
    let result = unsafe { ShellExecuteW(null_mut(), verb.as_ptr(), address.as_ptr(), null(), null(), SW_SHOWNORMAL) };
    // Anything above 32 means that it worked
    if result as usize > 32 { Ok(()) } else { Err(std::io::Error::last_os_error().to_string()) }
}

/// Runs before anything else.
#[cfg(target_os = "linux")]
pub fn prepare() {
    // With the driver of Nvidia, the usual way of drawing often leaves the window empty
    let is_set = std::env::var_os("WEBKIT_DISABLE_DMABUF_RENDERER").is_some();
    if !is_set && Path::new("/proc/driver/nvidia/version").exists() {
        // SAFETY: no other thread is running yet
        unsafe { std::env::set_var("WEBKIT_DISABLE_DMABUF_RENDERER", "1") };
    }
}

#[cfg(target_os = "macos")]
pub fn prepare() {}

/// macOS has one menu for all of a program. Without the part for editing, ⌘C and ⌘V do nothing.
#[cfg(target_os = "macos")]
pub fn menu(app: &tauri::AppHandle) -> tauri::Result<tauri::menu::Menu<tauri::Wry>> {
    use tauri::menu::{AboutMetadata, MenuBuilder, MenuItem, PredefinedMenuItem as Item, SubmenuBuilder};

    let name = "FMath Code";
    let about = AboutMetadata {
        name: Some(name.into()),
        version: Some(env!("CARGO_PKG_VERSION").into()),
        ..Default::default()
    };
    // Not the usual item, because that one ends the program before the page can save the drafts
    let quit = MenuItem::with_id(app, QUIT, format!("Thoát {name}"), true, Some("Cmd+Q"))?;
    let program = SubmenuBuilder::new(app, name)
        .item(&Item::about(app, Some(&format!("Giới thiệu {name}")), Some(about))?)
        .separator()
        .item(&Item::hide(app, Some(&format!("Ẩn {name}")))?)
        .item(&Item::hide_others(app, Some("Ẩn các chương trình khác"))?)
        .item(&Item::show_all(app, Some("Hiện tất cả"))?)
        .separator()
        .item(&quit)
        .build()?;
    let edit = SubmenuBuilder::new(app, "Sửa")
        .item(&Item::undo(app, Some("Hoàn tác"))?)
        .item(&Item::redo(app, Some("Làm lại"))?)
        .separator()
        .item(&Item::cut(app, Some("Cắt"))?)
        .item(&Item::copy(app, Some("Chép"))?)
        .item(&Item::paste(app, Some("Dán"))?)
        .item(&Item::select_all(app, Some("Chọn tất cả"))?)
        .build()?;
    let window = SubmenuBuilder::new(app, "Cửa sổ")
        .item(&Item::minimize(app, Some("Thu nhỏ"))?)
        .item(&Item::maximize(app, Some("Phóng to"))?)
        .item(&Item::fullscreen(app, Some("Toàn màn hình"))?)
        .separator()
        .item(&Item::close_window(app, Some("Đóng"))?)
        .build()?;
    MenuBuilder::new(app).items(&[&program, &edit, &window]).build()
}

/// The item of the menu above that closes the window, as its button does.
#[cfg(target_os = "macos")]
pub const QUIT: &str = "quit";

#[cfg(windows)]
pub fn prepare() {
    use windows_sys::Win32::System::Diagnostics::Debug::{
        SEM_FAILCRITICALERRORS, SEM_NOGPFAULTERRORBOX, SEM_NOOPENFILEERRORBOX, SetErrorMode,
    };
    // A crash in a solution is shown in the window, not in a dialog of Windows. Programs that are started inherit this.
    // SAFETY: no preconditions
    unsafe { SetErrorMode(SEM_FAILCRITICALERRORS | SEM_NOGPFAULTERRORBOX | SEM_NOOPENFILEERRORBOX) };
}

pub fn cannot_start(reason: &str) {
    let advice = if cfg!(windows) {
        "FMath Code cần Microsoft Edge WebView2. Hãy cài lại FMath Code hoặc cài WebView2 rồi mở lại."
    } else if cfg!(target_os = "macos") {
        "Hãy tải lại FMath Code rồi kéo vào thư mục Applications."
    } else {
        "Hãy cài lại gói fmath-code rồi mở lại."
    };
    eprintln!("FMath Code: {reason}");
    rfd::MessageDialog::new()
        .set_level(rfd::MessageLevel::Error)
        .set_title("Không mở được FMath Code")
        .set_description(format!("{advice}\n\n{reason}"))
        .show();
    std::process::exit(1);
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_web_pages_are_opened() {
        let server = "http://127.0.0.1:9";
        for bad in ["file:///etc/passwd", "javascript:alert(1)", "ms-settings:", "/usr/bin/xterm", "http://a.vn/"] {
            assert!(open_link(bad, server).is_err(), "{bad}");
        }
    }

    #[test]
    fn sources_lose_the_marks_of_windows() {
        let path = std::env::temp_dir().join(format!("fmath-source-{}.cpp", std::process::id()));
        fs::write(&path, b"\xef\xbb\xbfint x;\r\nint y;\n").unwrap();
        assert_eq!(read_source(&path).unwrap().text, "int x;\nint y;\n");
        fs::remove_file(path).unwrap();
    }
}

//! Lets tests/webdriver.mjs work the page on systems that have no WebDriver for it, which is macOS. It needs the feature
//! "driver", and what people install is built without it.

use std::{
    io::{self, BufRead, BufReader, Read, Write},
    net::{TcpListener, TcpStream},
    sync::mpsc,
    thread,
    time::Duration,
};

use tauri::WebviewWindow;

const ADDRESS: &str = "127.0.0.1:18766";

/// Answers POST requests: the script in the body is run in the page, and its value goes back as JSON.
pub fn listen(window: WebviewWindow) {
    let listener = TcpListener::bind(ADDRESS).expect("the port of the driver is free");
    thread::spawn(move || {
        for stream in listener.incoming().flatten() {
            if let Err(error) = answer(&stream, &window) {
                eprintln!("driver: {error}");
            }
        }
    });
}

fn answer(mut stream: &TcpStream, window: &WebviewWindow) -> io::Result<()> {
    let mut reader = BufReader::new(stream);
    let (mut line, mut length, mut path) = (String::new(), 0, String::new());
    loop {
        line.clear();
        reader.read_line(&mut line)?;
        let text = line.trim();
        if text.is_empty() {
            break;
        }
        if path.is_empty() {
            path = text.split(' ').nth(1).unwrap_or("/").to_owned();
        } else if let Some((_, value)) =
            text.split_once(':').filter(|(name, _)| name.eq_ignore_ascii_case("content-length"))
        {
            length = value.trim().parse().map_err(io::Error::other)?;
        }
    }
    let mut script = vec![0; length];
    reader.read_exact(&mut script)?;

    let value = if path == "/close" {
        window.close().map_err(io::Error::other)?;
        "null".to_owned()
    } else {
        let (sender, receiver) = mpsc::channel();
        window
            .eval_with_callback(String::from_utf8_lossy(&script), move |value| drop(sender.send(value)))
            .map_err(io::Error::other)?;
        receiver.recv_timeout(Duration::from_secs(10)).map_err(io::Error::other)?
    };
    let value = if value.is_empty() { "null" } else { &value };
    write!(
        stream,
        "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{value}",
        value.len()
    )
}

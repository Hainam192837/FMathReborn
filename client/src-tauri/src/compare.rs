//! Compares two outputs the way the judge's standard checker does.

use serde::Serialize;

#[derive(Clone, Copy, PartialEq, Eq)]
enum Gap {
    None,
    Space,
    Line,
}

fn is_white(byte: u8) -> bool {
    matches!(byte, b' ' | b'\t' | 0x0b | 0x0c | b'\n' | b'\r')
}

/// Moves past the white space at `at`, and tells whether it held a line break.
fn skip_white(text: &[u8], at: &mut usize) -> Gap {
    let mut gap = Gap::None;
    while let Some(&byte) = text.get(*at).filter(|byte| is_white(**byte)) {
        if matches!(byte, b'\n' | b'\r') {
            gap = Gap::Line;
        } else if gap == Gap::None {
            gap = Gap::Space;
        }
        *at += 1;
    }
    gap
}

/// The amount of white space does not matter, but a line break is not the same as a space.
pub fn same(expected: &[u8], actual: &[u8]) -> bool {
    let (mut e, mut a) = (0, 0);
    skip_white(expected, &mut e);
    skip_white(actual, &mut a);
    loop {
        let gaps = (skip_white(expected, &mut e), skip_white(actual, &mut a));
        if e == expected.len() || a == actual.len() {
            return e == expected.len() && a == actual.len();
        }
        if gaps.0 != gaps.1 {
            return false;
        }
        while e < expected.len() && !is_white(expected[e]) {
            if actual.get(a) != Some(&expected[e]) {
                return false;
            }
            e += 1;
            a += 1;
        }
    }
}

#[derive(Debug, PartialEq, Serialize)]
pub struct Difference {
    /// Counted from 1, empty lines included.
    pub line: usize,
    pub expected: Option<String>,
    pub actual: Option<String>,
}

fn lines(text: &[u8]) -> Vec<(usize, Vec<&[u8]>)> {
    text.split(|byte| *byte == b'\n')
        .enumerate()
        .map(|(number, line)| {
            (number + 1, line.split(|byte| is_white(*byte)).filter(|word| !word.is_empty()).collect())
        })
        .filter(|(_, words): &(usize, Vec<&[u8]>)| !words.is_empty())
        .collect()
}

fn show(words: &[&[u8]]) -> String {
    const LONGEST: usize = 200;
    let text = String::from_utf8_lossy(&words.join(&b' ')).into_owned();
    if text.chars().count() <= LONGEST {
        return text;
    }
    text.chars().take(LONGEST).chain(['…']).collect()
}

/// The first line that differs, to point at in the program's own output.
pub fn first_difference(expected: &[u8], actual: &[u8]) -> Option<Difference> {
    let (expected, actual) = (lines(expected), lines(actual));
    let last_line = actual.last().map_or(0, |(number, _)| *number);
    (0..expected.len().max(actual.len())).find_map(|index| {
        let (wanted, got) = (expected.get(index), actual.get(index));
        if wanted.map(|(_, words)| words) == got.map(|(_, words)| words) {
            return None;
        }
        Some(Difference {
            line: got.map_or(last_line + 1, |(number, _)| *number),
            expected: wanted.map(|(_, words)| show(words)),
            actual: got.map(|(_, words)| show(words)),
        })
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn white_space_is_forgiven_but_line_breaks_count() {
        assert!(same(b"1 2 3\n", b"1  2\t3"));
        assert!(same(b"1\n2\n", b"\n1\r\n\r\n2\r\n\n"));
        assert!(same(b"", b" \n"));
        assert!(!same(b"1 2", b"1\n2"));
        assert!(!same(b"1 2", b"1 2 3"));
        assert!(!same(b"12", b"1 2"));
        assert!(!same(b"10", b"1"));
        assert!(!same(b"1", b"10"));
        assert!(!same(b"YES", b"yes"));
    }

    #[test]
    fn points_at_the_first_wrong_line() {
        assert_eq!(first_difference(b"1 2\n3\n", b"1  2 \r\n3"), None);
        let found = first_difference(b"1\n2\n3\n", b"1\n\n5\n3\n").unwrap();
        assert_eq!((found.line, found.expected.as_deref(), found.actual.as_deref()), (3, Some("2"), Some("5")));
        let missing = first_difference(b"1\n2", b"1\n").unwrap();
        assert_eq!((missing.line, missing.expected.as_deref(), missing.actual), (2, Some("2"), None));
        let extra = first_difference(b"1", b"1\n2").unwrap();
        assert_eq!((extra.line, extra.expected, extra.actual.as_deref()), (2, None, Some("2")));
    }
}

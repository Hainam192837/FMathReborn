//! The fonts of this computer, for the person to pick one for statements and one for code.

#[cfg(not(target_os = "macos"))]
use std::io::Error;
use std::{collections::BTreeMap, io::Result};

use serde::Serialize;

#[derive(Debug, PartialEq, Serialize)]
pub struct Font {
    pub name: String,
    /// Every letter is as wide as the others.
    pub fixed: bool,
    /// Has the letters of Vietnamese.
    pub vietnamese: bool,
}

/// One entry for each family, sorted by name. A family has what any of its files has.
fn families(found: impl IntoIterator<Item = Font>) -> Vec<Font> {
    let mut all: BTreeMap<String, Font> = BTreeMap::new();
    for font in found {
        let name = font.name.trim();
        // Names with a dot or an @ in front are for the system only
        if name.is_empty() || name.starts_with(['.', '@']) {
            continue;
        }
        let entry = all.entry(name.to_lowercase()).or_insert_with(|| Font {
            name: name.to_owned(),
            fixed: false,
            vietnamese: false,
        });
        entry.fixed |= font.fixed;
        entry.vietnamese |= font.vietnamese;
    }
    all.into_values().collect()
}

/// Reads what fc-list prints with the format below.
#[cfg(any(target_os = "linux", test))]
fn read_list(text: &str) -> Vec<Font> {
    families(text.lines().filter_map(|line| {
        let mut parts = line.split('\t');
        let (name, spacing, languages) = (parts.next()?, parts.next()?, parts.next()?);
        let speaks = |language: &str| languages.split('|').any(|one| one == language);
        // Many fonts for code do not say that they are, except in their name
        let fixed = spacing.parse::<u32>().is_ok_and(|spacing| spacing >= 90)
            || name.split_whitespace().any(|word| matches!(word, "Mono" | "Code" | "Monospace" | "Console"));
        speaks("en").then(|| Font { name: name.to_owned(), fixed, vietnamese: speaks("vi") })
    }))
}

#[cfg(target_os = "linux")]
pub fn list() -> Result<Vec<Font>> {
    let output = std::process::Command::new("fc-list")
        .args([":scalable=true", "--format", "%{family[0]}\t%{spacing}\t%{lang}\n"])
        .output()?;
    if !output.status.success() {
        return Err(Error::other("fc-list failed"));
    }
    Ok(read_list(&String::from_utf8_lossy(&output.stdout)))
}

#[cfg(target_os = "macos")]
pub fn list() -> Result<Vec<Font>> {
    use std::ptr::null;

    use objc2_core_foundation::{CFDictionary, CFString};
    use objc2_core_text::{
        CTFont, CTFontDescriptor, CTFontManagerCopyAvailableFontFamilyNames, CTFontSymbolicTraits,
        kCTFontFamilyNameAttribute,
    };

    // SAFETY: the array that CoreText gives holds the names of the families
    let names = unsafe { CTFontManagerCopyAvailableFontFamilyNames() };
    // SAFETY: as above
    let names = unsafe { names.cast_unchecked::<CFString>() };
    Ok(families(names.iter().filter_map(|name| {
        // SAFETY: the dictionary has the type that belongs to this key, and a font needs no matrix
        let font = unsafe {
            let attributes = CFDictionary::from_slices(&[kCTFontFamilyNameAttribute], &[&*name]);
            let descriptor = CTFontDescriptor::with_attributes(attributes.as_opaque());
            CTFont::with_font_descriptor(&descriptor, 12.0, null())
        };
        // SAFETY: both only read the font
        let (traits, letters) = unsafe { (font.symbolic_traits(), font.character_set()) };
        let has = |text: &str| text.chars().all(|letter| letters.is_long_character_member(letter as u32));
        has("aZ").then(|| Font {
            name: name.to_string(),
            fixed: traits.contains(CTFontSymbolicTraits::TraitMonoSpace),
            vietnamese: has("đƯạễỹ"),
        })
    })))
}

#[cfg(windows)]
pub fn list() -> Result<Vec<Font>> {
    use std::ptr::null_mut;

    use windows_sys::Win32::{
        Foundation::LPARAM,
        Graphics::Gdi::{
            ANSI_CHARSET, DEFAULT_CHARSET, EnumFontFamiliesExW, FIXED_PITCH, GetDC, LOGFONTW, RASTER_FONTTYPE,
            ReleaseDC, TEXTMETRICW, VIETNAMESE_CHARSET,
        },
    };

    /// Called once for each alphabet of each font.
    unsafe extern "system" fn meet(font: *const LOGFONTW, _: *const TEXTMETRICW, kind: u32, found: LPARAM) -> i32 {
        // SAFETY: Windows gives a font that is valid during this call, and `found` as it was handed over below
        let (font, found) = unsafe { (&*font, &mut *(found as *mut Vec<Font>)) };
        let charset = font.lfCharSet;
        if kind & RASTER_FONTTYPE == 0 && (charset == ANSI_CHARSET || charset == VIETNAMESE_CHARSET) {
            let length = font.lfFaceName.iter().position(|&unit| unit == 0).unwrap_or(font.lfFaceName.len());
            found.push(Font {
                name: String::from_utf16_lossy(&font.lfFaceName[..length]),
                fixed: font.lfPitchAndFamily & 3 == FIXED_PITCH,
                vietnamese: charset == VIETNAMESE_CHARSET,
            });
        }
        1
    }

    let mut found: Vec<Font> = Vec::new();
    // SAFETY: the screen is given back, and `found` lives longer than the call that fills it
    unsafe {
        let screen = GetDC(null_mut());
        if screen.is_null() {
            return Err(Error::last_os_error());
        }
        let every = LOGFONTW { lfCharSet: DEFAULT_CHARSET, ..std::mem::zeroed() };
        EnumFontFamiliesExW(screen, &every, Some(meet), &raw mut found as LPARAM, 0);
        ReleaseDC(null_mut(), screen);
    }
    Ok(families(found))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_list_has_each_family_once() {
        let text = "DejaVu Sans\t\ten|vi\nDejaVu Sans\t\ten\nDejaVu Sans Mono\t100\ten|vi\nFira Code\t\ten|fr\n\
                    Noto Emoji\t\tund-zsye\n.Hidden\t\ten|vi\n\t\ten\nbroken line\n";
        let font = |name: &str, fixed, vietnamese| Font { name: name.into(), fixed, vietnamese };
        assert_eq!(
            read_list(text),
            [font("DejaVu Sans", false, true), font("DejaVu Sans Mono", true, true), font("Fira Code", true, false)],
        );
    }

    #[test]
    fn this_computer_has_fonts() {
        let fonts = list().expect("lists");
        assert!(fonts.iter().any(|font| font.vietnamese), "{fonts:?}");
        assert!(fonts.iter().any(|font| font.fixed), "{fonts:?}");
    }
}

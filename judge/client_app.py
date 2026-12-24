"""FMath Code, the program for the computer: its versions, and where people get it."""

RELEASES = "https://github.com/Hainam192837/FMathReborn/releases"

# Raise LATEST after GitHub has released a new version, because /download links to its files from then on.
# Programs older than OLDEST ask to be updated before they go on.
LATEST = "1.1.1"
OLDEST = "1.0.0"

# The names of the files are made in .github/workflows/client.yml
FILES = {"windows": "windows.exe", "macos": "macos.dmg", "ubuntu": "ubuntu.deb"}


def file_name(system):
    return f"FMath-Code-{LATEST}-{FILES[system]}"


def download_url(system):
    return f"{RELEASES}/download/client-{LATEST}/{file_name(system)}"

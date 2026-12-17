"""Find a Chromium browser already installed on this computer.

Search fallback drives that browser. Companion does not download Playwright's
own Chromium build.
"""

import os
import sys
from pathlib import Path


class SystemBrowser:
    def __init__(self, name: str, kind: str, executable: Path, channel: str | None):
        self.name = name
        self.kind = kind
        self.executable = executable
        self.channel = channel


def detect_system_browser() -> SystemBrowser | None:
    if sys.platform == "win32":
        return _detect_windows()
    if sys.platform == "darwin":
        return _detect_macos()
    return _detect_linux()


def _first_file(paths: list[Path]) -> Path | None:
    for path in paths:
        if path.is_file():
            return path
    return None


def _app_path(exe_name: str) -> Path | None:
    if sys.platform != "win32":
        return None
    import winreg

    subkey = rf"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\{exe_name}"
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
            try:
                with winreg.OpenKey(hive, subkey, access=winreg.KEY_READ | view) as key:
                    value, _ = winreg.QueryValueEx(key, "")
            except OSError:
                continue
            path = Path(str(value).strip('"'))
            if path.is_file():
                return path
    return None


def _program_files() -> list[Path]:
    roots = []
    for name in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        value = os.environ.get(name)
        if value:
            roots.append(Path(value))
    return roots


def _detect_windows() -> SystemBrowser | None:
    edge = _app_path("msedge.exe") or _first_file(
        [root / "Microsoft" / "Edge" / "Application" / "msedge.exe" for root in _program_files()]
    )
    if edge:
        return SystemBrowser("Microsoft Edge", "edge", edge, "msedge")

    chrome = _app_path("chrome.exe") or _first_file(
        [root / "Google" / "Chrome" / "Application" / "chrome.exe" for root in _program_files()]
    )
    if chrome:
        return SystemBrowser("Google Chrome", "chrome", chrome, "chrome")

    webview = _newest_webview()
    if webview:
        return SystemBrowser("Microsoft Edge WebView2", "webview2", webview, None)
    return None


def _newest_webview() -> Path | None:
    found: list[Path] = []
    for root in _program_files():
        application = root / "Microsoft" / "EdgeWebView" / "Application"
        if application.is_dir():
            found.extend(path for path in application.glob("*/msedgewebview2.exe") if path.is_file())
    if not found:
        return None
    return max(found, key=lambda path: path.stat().st_mtime)


def _detect_macos() -> SystemBrowser | None:
    candidates = (
        ("Google Chrome", "chrome", "chrome", "Google Chrome.app/Contents/MacOS/Google Chrome"),
        ("Microsoft Edge", "edge", "msedge", "Microsoft Edge.app/Contents/MacOS/Microsoft Edge"),
    )
    for name, kind, channel, relative in candidates:
        executable = Path("/Applications") / relative
        if executable.is_file():
            return SystemBrowser(name, kind, executable, channel)
    return None


def _detect_linux() -> SystemBrowser | None:
    candidates = (
        ("Google Chrome", "chrome", "chrome", ("/usr/bin/google-chrome", "/usr/bin/google-chrome-stable")),
        ("Microsoft Edge", "edge", "msedge", ("/usr/bin/microsoft-edge", "/usr/bin/microsoft-edge-stable")),
    )
    for name, kind, channel, paths in candidates:
        executable = _first_file([Path(path) for path in paths])
        if executable:
            return SystemBrowser(name, kind, executable, channel)
    return None

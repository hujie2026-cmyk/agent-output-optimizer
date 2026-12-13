"""Open a workpage in a standard Edge window on explicit user request."""
import os
from pathlib import Path
import subprocess
import urllib.parse


def edge_path():
    try:
        import winreg
        for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            try:
                with winreg.OpenKey(root, r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\msedge.exe") as key:
                    candidate = winreg.QueryValue(key, None)
                    if Path(candidate).is_file():
                        return candidate
            except OSError:
                pass
    except ImportError:
        pass
    for directory in (os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)"),
                      os.environ.get("PROGRAMFILES", r"C:\Program Files"),
                      os.environ.get("LOCALAPPDATA", "")):
        candidate = Path(directory) / "Microsoft/Edge/Application/msedge.exe"
        if candidate.is_file():
            return str(candidate)
    return None


def open_in_browser(url):
    browser = edge_path()
    if not browser:
        raise OSError("未找到 Microsoft Edge，请安装 Edge 后重试")
    return subprocess.Popen([browser, "--new-window", url],
                            creationflags=0x08000000 if os.name == "nt" else 0)


def view_url(port, file_path, ticket=""):
    return f"http://127.0.0.1:{port}/view?" + urllib.parse.urlencode(
        {"file": str(file_path), "external": "1", "ticket": ticket})

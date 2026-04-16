"""WeChat automation for Windows (run from WSL or Windows Python).

Uses pyautogui to control the Windows WeChat desktop app via keyboard
simulation. Supports sending text messages and images to contacts/groups.

Requirements:
    - Windows Python 3.x (not WSL Python) with: pyautogui, pyperclip, Pillow, pywin32
    - WeChat desktop app open and logged in on Windows
"""

import argparse
import ctypes
import io
import os
import sys
from pathlib import Path
from time import sleep

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

import pyautogui
import pyperclip
import win32con
import win32gui

pyautogui.PAUSE = 0.15

WECHAT_CLASSES = {"WeChatMainWndForPC", "Qt51514QWindowIcon"}


def _release_all_keys() -> None:
    """Release all modifier keys to prevent ghost key states."""
    u = ctypes.windll.user32
    for vk in (0x12, 0xA4, 0xA5, 0x11, 0xA2, 0xA3, 0x10, 0xA0, 0xA1, 0x5B, 0x5C):
        u.keybd_event(vk, 0, 2, 0)
    sleep(0.1)


def _safe_hotkey(*keys: str) -> None:
    """Press a key combination with guaranteed modifier release."""
    _release_all_keys()
    try:
        for k in keys:
            pyautogui.keyDown(k)
            sleep(0.05)
        sleep(0.05)
    finally:
        for k in reversed(keys):
            pyautogui.keyUp(k)
            sleep(0.05)
    _release_all_keys()


def _find_wechat_hwnd() -> int | None:
    """Find the main WeChat window handle by class name.

    Returns the largest visible WeChat window, or None if not found.
    """
    best_hwnd = None
    best_area = 0

    def cb(hwnd: int, _: None) -> None:
        nonlocal best_hwnd, best_area
        if win32gui.GetClassName(hwnd) in WECHAT_CLASSES and win32gui.IsWindowVisible(hwnd):
            title = win32gui.GetWindowText(hwnd)
            if title:
                r = win32gui.GetWindowRect(hwnd)
                area = (r[2] - r[0]) * (r[3] - r[1])
                if area > best_area:
                    best_hwnd = hwnd
                    best_area = area

    win32gui.EnumWindows(cb, None)
    return best_hwnd


def _focus_wechat() -> None:
    """Bring the visible WeChat window to the foreground.

    Raises:
        SystemExit: If no visible WeChat window is found.
    """
    hwnd = _find_wechat_hwnd()
    if not hwnd:
        print("ERROR: No visible WeChat/Weixin window found.", file=sys.stderr)
        print("Please open WeChat manually and try again.", file=sys.stderr)
        sys.exit(1)

    win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
    sleep(0.1)
    ctypes.windll.user32.SwitchToThisWindow(hwnd, True)
    sleep(0.5)

    # Verify it actually got focus
    fg = win32gui.GetForegroundWindow()
    if fg != hwnd:
        print("WARNING: Could not bring WeChat to foreground.", file=sys.stderr)
        print("Please click on the WeChat window and try again.", file=sys.stderr)
        sys.exit(1)


def _copy_image_to_clipboard(image_path: str) -> None:
    """Copy an image file to the Windows clipboard as a bitmap.

    Args:
        image_path: Path to the image file (PNG, JPG, BMP, etc.).
    """
    import win32clipboard
    from PIL import Image

    img = Image.open(image_path)
    if img.mode != "RGBA":
        img = img.convert("RGBA")

    buf = io.BytesIO()
    img.save(buf, format="BMP")
    dib_data = buf.getvalue()[14:]  # strip BMP file header

    win32clipboard.OpenClipboard()
    try:
        win32clipboard.EmptyClipboard()
        win32clipboard.SetClipboardData(win32clipboard.CF_DIB, dib_data)
    finally:
        win32clipboard.CloseClipboard()


def search_friend(name: str) -> None:
    """Search for a contact by name and open the chat.

    Args:
        name: Exact contact or group name as displayed in WeChat.
    """
    _focus_wechat()
    _safe_hotkey("ctrl", "f")
    sleep(0.5)
    pyperclip.copy(name)
    _safe_hotkey("ctrl", "v")
    sleep(0.5)
    pyautogui.press("enter")
    sleep(0.5)


def send_message(message: str) -> None:
    """Send a text message to the currently open chat.

    Args:
        message: Text message content.
    """
    _release_all_keys()
    pyperclip.copy(message)
    _safe_hotkey("ctrl", "v")
    sleep(0.3)
    pyautogui.press("enter")


def send_image(image_path: str) -> None:
    """Send an image to the currently open chat.

    Args:
        image_path: Path to the image file.
    """
    _copy_image_to_clipboard(image_path)
    _release_all_keys()
    _safe_hotkey("ctrl", "v")
    sleep(0.5)
    pyautogui.press("enter")


def take_screenshot(save_path: str = "screenshot.png") -> str:
    """Take a screenshot and save it.

    Args:
        save_path: File path to save the screenshot.

    Returns:
        The absolute path of the saved screenshot.
    """
    img = pyautogui.screenshot()
    img.save(save_path)
    return str(Path(save_path).resolve())


def main() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description="Send messages/images via WeChat")
    parser.add_argument("--name", required=True, help="Contact or group name")
    parser.add_argument("--message", help="Text message to send")
    parser.add_argument("--image_path", help="Path to image file")
    args = parser.parse_args()

    if not args.message and not args.image_path:
        parser.error("At least one of --message or --image_path is required")

    # Step 1: Verify WeChat is visible
    _focus_wechat()
    sleep(0.5)

    # Step 2: Search contact
    search_friend(args.name)
    sleep(1)

    # Step 3: Send
    if args.message:
        send_message(args.message)
        sleep(0.5)

    if args.image_path:
        send_image(args.image_path)
        sleep(0.5)


if __name__ == "__main__":
    main()

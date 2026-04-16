"""WeChat automation for Windows (run from WSL or Windows Python).

Uses pyautogui to control the Windows WeChat desktop app via keyboard
simulation. Supports sending text messages and images to contacts/groups.

Requirements:
    - Windows Python 3.x (not WSL Python) with: pyautogui, pyperclip, Pillow
    - WeChat desktop app installed and logged in on Windows
"""

import argparse
import io
import os
import struct
import subprocess
import sys
from pathlib import Path
from time import sleep

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

import pyautogui
import pyperclip

pyautogui.PAUSE = 0.05


def _copy_image_to_clipboard(image_path: str) -> None:
    """Copy an image file to the Windows clipboard as a bitmap.

    Args:
        image_path: Path to the image file (PNG, JPG, BMP, etc.).
    """
    # pylint: disable=import-outside-toplevel
    import win32clipboard
    from PIL import Image

    img = Image.open(image_path)
    if img.mode != "RGBA":
        img = img.convert("RGBA")

    # BMP DIB format for clipboard
    buf = io.BytesIO()
    img.save(buf, format="BMP")
    dib_data = buf.getvalue()[14:]  # strip BMP file header (14 bytes)

    win32clipboard.OpenClipboard()
    try:
        win32clipboard.EmptyClipboard()
        win32clipboard.SetClipboardData(win32clipboard.CF_DIB, dib_data)
    finally:
        win32clipboard.CloseClipboard()


def open_wechat() -> None:
    """Open WeChat via its Start Menu shortcut."""
    shortcut = os.environ.get("WECHAT_EXE_PATH")
    if not shortcut:
        raise RuntimeError("WECHAT_EXE_PATH not set. Copy .env.example to .env and configure it.")
    subprocess.Popen(["cmd", "/c", "start", "", shortcut])


def search_friend(name: str) -> None:
    """Search for a contact by name in WeChat.

    Args:
        name: Exact contact or group name as shown in WeChat.
    """
    # Ctrl+F to open search in Windows WeChat
    pyautogui.hotkey("ctrl", "f")
    sleep(0.3)
    pyperclip.copy(name)
    pyautogui.hotkey("ctrl", "v")
    sleep(0.5)
    pyautogui.press("enter")

    # Ensure chat window has focus
    pyautogui.hotkey("alt", "tab")
    sleep(0.2)
    pyautogui.hotkey("alt", "tab")


def send_message(message: str) -> None:
    """Send a text message to the currently open chat.

    Args:
        message: Text message content.
    """
    pyperclip.copy(message)
    pyautogui.hotkey("ctrl", "v")
    sleep(0.3)
    pyautogui.press("enter")


def send_image(image_path: str) -> None:
    """Send an image to the currently open chat.

    Args:
        image_path: Path to the image file.
    """
    _copy_image_to_clipboard(image_path)
    pyautogui.hotkey("ctrl", "v")
    sleep(0.5)
    pyautogui.press("enter")


def take_screenshot(save_path: str = "screenshot.png") -> str:
    """Take a screenshot of the entire screen and save it.

    Args:
        save_path: File path to save the screenshot. Defaults to 'screenshot.png'.

    Returns:
        The absolute path of the saved screenshot.
    """
    img = pyautogui.screenshot()
    img.save(save_path)
    return str(Path(save_path).resolve())


def main() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Send messages and images via WeChat (Windows)"
    )
    parser.add_argument("--name", type=str, required=True, help="Contact or group name")
    parser.add_argument("--message", type=str, help="Text message to send")
    parser.add_argument("--image_path", type=str, help="Path to image file")
    args = parser.parse_args()

    if not args.message and not args.image_path:
        parser.error("At least one of --message or --image_path is required")

    open_wechat()
    sleep(1)

    search_friend(args.name)
    sleep(1)

    if args.message:
        send_message(args.message)
        sleep(0.5)

    if args.image_path:
        send_image(args.image_path)
        sleep(0.5)


if __name__ == "__main__":
    main()

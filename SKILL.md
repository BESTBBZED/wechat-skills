---
name: WeChat (Windows)
description: "Windows WeChat automation — send messages and images via pyautogui keyboard simulation. Works from Windows Python (or WSL calling Windows Python). Use when asked to send WeChat messages, share images via WeChat, or automate WeChat on Windows."
---

# WeChat (Windows)

Send text messages, images, and take screenshots through the Windows WeChat desktop app using keyboard simulation.

## Pre-Flight Checklist

Before running any commands, the agent MUST complete these checks in order.

### Step 1: Verify Windows Python

Run this from the user's environment to locate a working Windows Python:

```bash
# From WSL — try common locations
for p in \
  "/mnt/c/Python3*/python.exe" \
  "/mnt/c/Program Files/Python3*/python.exe" \
  "/mnt/c/Users/*/AppData/Local/Programs/Python/Python3*/python.exe" \
  "/mnt/c/Users/*/AppData/Local/Microsoft/WindowsApps/python3.exe"; do
  resolved=$(ls $p 2>/dev/null | head -1)
  if [ -n "$resolved" ]; then
    "$resolved" --version 2>/dev/null && echo "FOUND: $resolved" && break
  fi
done
```

```powershell
# From PowerShell / CMD
python --version 2>$null || python3 --version 2>$null
where.exe python 2>$null || where.exe python3 2>$null
```

If a working Python 3.x is found, record its full path as `WIN_PYTHON` and proceed to Step 2.

If Python is NOT found, go to Step 1b.

### Step 1b: Install Python (requires human approval)

> **⚠️ STOP — Ask the user for permission before proceeding.**
>
> Say: *"Windows Python is not installed. I need to download and install Python 3.x on your Windows system. This will run an installer with admin privileges. Approve?"*

Only after explicit user approval, run:

```powershell
# Download Python installer
curl -o "$env:TEMP\python-installer.exe" "https://www.python.org/ftp/python/3.12.4/python-3.12.4-amd64.exe"

# Install silently with PATH enabled
Start-Process -Wait -FilePath "$env:TEMP\python-installer.exe" -ArgumentList '/quiet', 'InstallAllUsers=1', 'PrependPath=1'

# Verify
python --version
```

From WSL (calls PowerShell on the Windows side):

```bash
powershell.exe -Command "
  curl -o \$env:TEMP\\python-installer.exe 'https://www.python.org/ftp/python/3.12.4/python-3.12.4-amd64.exe';
  Start-Process -Wait -FilePath \$env:TEMP\\python-installer.exe -ArgumentList '/quiet','InstallAllUsers=1','PrependPath=1'
"
```

After install, re-run Step 1 to locate the executable.

### Step 2: Install Python Dependencies

```bash
"$WIN_PYTHON" -m pip install pyautogui pyperclip Pillow pywin32 python-dotenv
```

Verify:

```bash
"$WIN_PYTHON" -c "import pyautogui, pyperclip, dotenv; print('OK')"
```

### Step 3: Configure Environment

Copy `.env.example` to `.env` in the project root and adjust if needed:

```bash
cp .env.example .env
```

Edit `.env` if the WeChat shortcut is at a non-default location:

```
WECHAT_EXE_PATH=C:\ProgramData\Microsoft\Windows\Start Menu\Programs\WeChat\WeChat.lnk
```

Then verify `WECHAT_EXE_PATH` is set and the target exists:

```bash
# Read the configured path
WECHAT_PATH=$(grep -oP '(?<=WECHAT_EXE_PATH=).*' .env)

if [ -z "$WECHAT_PATH" ]; then
  echo "ERROR: WECHAT_EXE_PATH is not set in .env"
  exit 1
fi

# Convert to WSL path and check existence
WSL_PATH="/mnt/c${WECHAT_PATH#C:}"
WSL_PATH=$(echo "$WSL_PATH" | tr '\\' '/')
if [ -f "$WSL_PATH" ]; then
  echo "OK: WeChat found at $WECHAT_PATH"
else
  echo "ERROR: WeChat not found at $WSL_PATH — update WECHAT_EXE_PATH in .env"
  exit 1
fi
```

Do NOT proceed to Step 4 until this check passes.

### Step 4: Verify WeChat Is Visible

```bash
powershell.exe -Command "Get-Process Weixin,WeChat -ErrorAction SilentlyContinue | Select-Object Id"
```

If the process is running but the script reports "No visible WeChat/Weixin window found", **ask the user** to manually open the WeChat window (e.g. click the system tray icon). Do NOT attempt to open WeChat programmatically from an invisible/tray state — it is unreliable.

## Usage

All commands use the Windows Python path discovered in Step 1.

```bash
WIN_PYTHON="/mnt/c/Users/<username>/AppData/Local/Programs/Python/Python312/python.exe"

# Send text message
"$WIN_PYTHON" scripts/main.py --name "Contact Name" --message "Hello!"

# Send image
"$WIN_PYTHON" scripts/main.py --name "Contact Name" --image_path "C:\Users\me\photo.png"

# Send both
"$WIN_PYTHON" scripts/main.py --name "Contact Name" --message "Check this" --image_path "C:\Users\me\photo.png"
```

### Screenshot

Call `take_screenshot()` from Python, or add `--screenshot` support via the script:

```python
from scripts.main import take_screenshot
path = take_screenshot("screen.png")
```

## Arguments

| Argument | Required | Description |
|----------|----------|-------------|
| `--name` | Yes | Contact or group name (must match exactly as shown in WeChat) |
| `--message` | At least one | Text message to send |
| `--image_path` | At least one | Path to image file (Windows path) |

## Environment Variables

Configured in `.env` (see `.env.example`):

| Variable | Description | Default |
|----------|-------------|---------|
| `WECHAT_EXE_PATH` | Path to WeChat executable or `.lnk` shortcut | *(required)* |

## How It Works

1. **Open WeChat** — launches via the configured `WECHAT_EXE_PATH` shortcut
2. **Search contact** — `Ctrl+F` → paste name → Enter
3. **Send message** — copy to clipboard → `Ctrl+V` → Enter
4. **Send image** — copy image to clipboard as BMP DIB → `Ctrl+V` → Enter
5. **Screenshot** — `pyautogui.screenshot()` → save to file

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `WECHAT_EXE_PATH not set` | Copy `.env.example` to `.env` and set the path |
| `ModuleNotFoundError: pyautogui` | Run pip install with **Windows** Python, not WSL Python |
| WeChat doesn't open | Verify the `.lnk` path exists: `ls "/mnt/c/ProgramData/Microsoft/Windows/Start Menu/Programs/WeChat/"` |
| Contact not found | Name must match exactly (including spaces, capitalization, Chinese characters) |
| Image not sent | Ensure path is a Windows-style path accessible from Windows Python |

## Important Notes

- Must run with **Windows Python** — WSL Python cannot access the Windows GUI or clipboard
- Do not use mouse or keyboard during execution
- WeChat must be logged in on the desktop app
- `.env` contains local config — do not commit it to version control

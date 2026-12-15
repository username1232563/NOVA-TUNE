# NOVA TUNE

A modern Windows PC control center for live hardware monitoring and cautious maintenance.

## Features

- Live CPU, memory and system-drive monitoring
- Windows system information
- Safe checklist of practical optimization steps
- Temporary-file scan and cleanup for the current user's TEMP folder
- Read-only overview of common Windows startup registry entries
- Integrated F1BER Drag Edit macro with configurable trigger, mouse button, scroll, delay and cooldown
- Dark interface with custom NOVA branding

## F1BER Drag Edit

Open the **Drag Edit** page, save your settings, then press **ARM**. Hold the configured keyboard key or Mouse 4/Mouse 5 side button to hold the selected mouse button; release the trigger to release it. Press **ESC** or **DISARM** for an emergency release. Settings are saved locally in the Windows app-data folder.

Global keyboard and mouse monitoring may require Windows security approval. Use the macro only where permitted by the game or application rules, and test it first in a harmless app.

## Safety

NOVA TUNE does not disable Windows services, modify registry optimization values, remove built-in Windows apps, interfere with anti-cheat software, or promise artificial FPS gains. Temporary-file cleanup requires confirmation and skips files Windows will not allow it to remove. Startup entries are read-only in this version.

Run as a normal user. Administrator access is not required.

## Run from source

Requires Windows 10/11 and Python 3.10+.

```powershell
py -m pip install -r requirements.txt
py main.py
```

## Download the EXE

Download **NOVA-TUNE-Setup.exe** from GitHub Releases and run it. The installer places NOVA TUNE in `C:\\Program Files\\NOVA TUNE`, adds a Start-menu shortcut, and can optionally add a desktop shortcut. Python is not required on the computer running the installed app. A portable `NOVA-TUNE.exe` is also included for users who prefer not to install.

## Build locally

```powershell
py -m pip install -r requirements.txt
py -m pip install pyinstaller
py -m PyInstaller --noconfirm --clean --onefile --windowed --name NOVA-TUNE main.py
```

The executable will be in `dist\NOVA-TUNE.exe`.

## License

MIT

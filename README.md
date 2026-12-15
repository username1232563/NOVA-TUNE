# NOVA TUNE

A modern Windows PC control center for live hardware monitoring and cautious maintenance.

## Features

- Live CPU, memory and system-drive monitoring
- Windows system information
- Safe checklist of practical optimization steps
- Temporary-file scan and cleanup for the current user's TEMP folder
- Read-only overview of common Windows startup registry entries
- Dark interface with custom NOVA branding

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

The GitHub Actions workflow builds `NOVA-TUNE.exe` on Windows and attaches it to a GitHub Release whenever a version tag such as `v1.0.0` is pushed.

## Build locally

```powershell
py -m pip install -r requirements.txt
py -m pip install pyinstaller
py -m PyInstaller --noconfirm --clean --onefile --windowed --name NOVA-TUNE main.py
```

The executable will be in `dist\NOVA-TUNE.exe`.

## License

MIT

#define MyAppName "NOVA TUNE"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "NOVA TUNE"
#define MyAppExeName "NOVA-TUNE.exe"

[Setup]
AppId={{D4F98F4B-7F4B-4B28-9F34-6D9AC12A8F11}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\NOVA TUNE
DefaultGroupName={#MyAppName}
OutputDir=installer-output
OutputBaseFilename=NOVA-TUNE-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64
UninstallDisplayIcon={app}\{#MyAppExeName}
CloseApplications=yes

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Files]
Source: "dist\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\NOVA TUNE"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\NOVA TUNE"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch NOVA TUNE"; Flags: postinstall nowait skipifsilent

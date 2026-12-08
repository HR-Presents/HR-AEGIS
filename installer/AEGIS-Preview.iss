#define MyAppName "A.E.G.I.S."
#define MyAppVersion "0.1.0"
#define MyAppPublisher "HR-Presents"

[Setup]
AppId=HR-Presents-AEGIS
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\HR-Presents\AEGIS
DefaultGroupName=A.E.G.I.S.
DisableProgramGroupPage=yes
OutputDir=C:\Users\HAZIQ\Desktop\AEGIS-Installer
OutputBaseFilename=AEGIS-Preview-Setup-x64
Compression=lzma2/fast
SolidCompression=no
DiskSpanning=yes
DiskSliceSize=2000000000
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.22000
WizardStyle=modern
UninstallDisplayName=A.E.G.I.S.
CloseApplications=yes
RestartApplications=no
SetupLogging=yes

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"

[Files]
Source: "C:\Users\HAZIQ\AppData\Local\HR-Presents\AEGIS-Release\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs; Excludes: ".runtime\*,__pycache__\*,*.pyc,*.log,*.sqlite3,*.sqlite3-wal,*.sqlite3-shm"

[Icons]
Name: "{autoprograms}\A.E.G.I.S."; Filename: "{app}\Launch-AEGIS.cmd"; WorkingDir: "{app}"
Name: "{autodesktop}\A.E.G.I.S."; Filename: "{app}\Launch-AEGIS.cmd"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\Launch-AEGIS.cmd"; Description: "Launch A.E.G.I.S."; Flags: postinstall nowait skipifsilent shellexec

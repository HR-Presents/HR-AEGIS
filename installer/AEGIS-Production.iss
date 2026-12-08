#define SourceRoot "C:\Users\HAZIQ\AppData\Local\HR-Presents\AEGIS-Production"

[Setup]
AppId=HR-Presents-AEGIS
AppName=A.E.G.I.S.
AppVersion=0.2.0
AppPublisher=HR-Presents
DefaultDirName={localappdata}\HR-Presents\AEGIS
DefaultGroupName=A.E.G.I.S.
OutputDir=C:\Users\HAZIQ\Desktop\AEGIS-Production-Installer
OutputBaseFilename=AEGIS-0.2.0-RC-Setup-x64
Compression=lzma2/fast
SolidCompression=no
DiskSpanning=yes
DiskSliceSize=2000000000
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.22000
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
SetupLogging=yes
UninstallDisplayName=A.E.G.I.S. by HR-Presents

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"

[Files]
Source: "{#SourceRoot}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs; Excludes: ".runtime\*,__pycache__\*,*.pyc,*.bak,*.log,*.sqlite3,*.sqlite3-wal,*.sqlite3-shm"

[Icons]
Name: "{group}\A.E.G.I.S."; Filename: "{app}\Launch-AEGIS.cmd"; WorkingDir: "{app}"
Name: "{autodesktop}\A.E.G.I.S."; Filename: "{app}\Launch-AEGIS.cmd"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\Launch-AEGIS.cmd"; Description: "Launch A.E.G.I.S."; Flags: nowait postinstall skipifsilent shellexec

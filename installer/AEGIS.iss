#ifndef StageRoot
  #error StageRoot is required
#endif

#ifndef OutputRoot
  #error OutputRoot is required
#endif

[Setup]
AppId=HR-Presents-AEGIS
AppName=A.E.G.I.S.
AppVersion=0.1.0
AppPublisher=HR-Presents
DefaultDirName={localappdata}\HR-Presents\AEGIS
DefaultGroupName=HR-Presents
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.22000
OutputDir={#OutputRoot}
OutputBaseFilename=AEGIS-Development-Setup-x64
Compression=lzma2/fast
SolidCompression=no
DiskSpanning=yes
DiskSliceSize=2000000000
WizardStyle=modern
SetupLogging=yes
UninstallDisplayName=A.E.G.I.S.
CloseApplications=no
RestartApplications=no
DisableProgramGroupPage=yes

[Tasks]
Name: desktopicon; Description: "Create a desktop shortcut"

[Files]
Source: "{#StageRoot}\application\*"; DestDir: "{app}\application"; Flags: ignoreversion recursesubdirs createallsubdirs; Excludes: "__pycache__,*.pyc,.runtime"
Source: "{#StageRoot}\portable-python\*"; DestDir: "{app}\portable-python"; Flags: ignoreversion recursesubdirs createallsubdirs; Excludes: "__pycache__,*.pyc"
Source: "{#StageRoot}\inference-engine\*"; DestDir: "{app}\inference-engine"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#StageRoot}\models\*"; DestDir: "{app}\models"; Flags: ignoreversion recursesubdirs createallsubdirs; Excludes: "*-partial*"
Source: "{#StageRoot}\assets\*"; DestDir: "{app}\assets"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#StageRoot}\Launch-AEGIS.cmd"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\A.E.G.I.S."; Filename: "{app}\Launch-AEGIS.cmd"; WorkingDir: "{app}"
Name: "{userdesktop}\A.E.G.I.S."; Filename: "{app}\Launch-AEGIS.cmd"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\Launch-AEGIS.cmd"; Description: "Launch A.E.G.I.S."; Flags: postinstall shellexec nowait skipifsilent

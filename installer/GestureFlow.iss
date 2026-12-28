; GestureFlow v1.0.0 — Inno Setup 6 Installer Script
; Builds a current-user Windows 10/11 x64 installer with zero admin prompt required.

#define MyAppName "GestureFlow"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Garv Pant"
#define MyAppURL "https://github.com/garvpant07-rgb/GestureFlow"
#define MyAppExeName "GestureFlow.exe"
#define DistDir "..\dist\GestureFlow"

[Setup]
; Stable GUID ensures future releases cleanly upgrade existing installations in place.
AppId={{9F4E2B7A-3C8D-4E12-A5B6-7D8E9F0A1B2C}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}/issues
AppUpdatesURL={#MyAppURL}/releases
VersionInfoVersion={#MyAppVersion}.0
VersionInfoDescription={#MyAppName} Desktop Installer
VersionInfoCompany={#MyAppPublisher}
VersionInfoProductName={#MyAppName}
VersionInfoProductVersion={#MyAppVersion}

; Per-user install in %LOCALAPPDATA%\Programs\GestureFlow — no administrator rights required.
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=commandline
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes

; Windows 10/11 x64
MinVersion=10.0
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

; Output & branding
OutputDir=..\release
OutputBaseFilename=GestureFlow-Setup-v{#MyAppVersion}
SetupIconFile=..\assets\gestureflow.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName}
WizardStyle=modern
WizardImageFile=wizard_large.bmp
WizardSmallImageFile=wizard_small.bmp
LicenseFile=..\LICENSE
InfoBeforeFile=..\THIRD_PARTY_NOTICES.txt

; Compression
Compression=lzma2/normal
SolidCompression=yes

; Smooth upgrades & clean app replacement
CloseApplications=yes
CloseApplicationsFilter={#MyAppExeName}
RestartApplications=no
AllowNoIcons=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[InstallDelete]
; Remove stale bundled binaries/assets from previous versions during in-place upgrades.
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "{#DistDir}\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#DistDir}\_internal\*"; DestDir: "{app}\_internal"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\THIRD_PARTY_NOTICES.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\licenses\*"; DestDir: "{app}\licenses"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"; Comment: "Touchless gesture-based scrolling utility"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"; Tasks: desktopicon; Comment: "Touchless gesture-based scrolling utility"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}\_internal"
Type: filesandordirs; Name: "{app}\licenses"
Type: dirifempty; Name: "{app}"

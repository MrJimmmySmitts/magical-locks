; Inno Setup script for the Windows installer: MagicalLocks-<version>-setup.exe.
;
; tools/build_desktop.py runs it after PyInstaller, passing the version and folders:
;
;     iscc /DAppVersion=0.14.2 /DSourceDir=dist\MagicalLocks /DOutputDir=dist magicallocks.iss
;
; It installs for the current user only (no admin rights) into
; %LOCALAPPDATA%\Programs\Magical Locks. The save is in %APPDATA%\MagicalLocks, which
; uninstalling leaves alone.

#ifndef AppVersion
  #error Pass /DAppVersion=x.y.z
#endif
#ifndef SourceDir
  #error Pass /DSourceDir=<the PyInstaller folder>
#endif
#ifndef OutputDir
  #define OutputDir "."
#endif

#define AppName "Magical Locks"
#define AppExe "MagicalLocks.exe"

[Setup]
; The AppId identifies the game across versions, so an update replaces the old one.
; Never change it.
AppId={{532E5F46-6121-432B-823D-817C5525CDB4}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=AlloWorld
AppPublisherURL=https://github.com/MrJimmmySmitts/magical-locks
AppSupportURL=https://github.com/MrJimmmySmitts/magical-locks/issues
AppUpdatesURL=https://github.com/MrJimmmySmitts/magical-locks/releases
AppCopyright=Copyright (c) 2026 AlloWorld
VersionInfoVersion={#AppVersion}
LicenseFile=..\..\LICENSE
PrivilegesRequired=lowest
MinVersion=10.0
DefaultDirName={autopf}\{#AppName}
DisableProgramGroupPage=yes
OutputDir={#OutputDir}
OutputBaseFilename=MagicalLocks-{#AppVersion}-setup
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[InstallDelete]
; An update replaces the whole program folder, so files an old version had don't linger.
Type: filesandordirs; Name: "{app}\_internal"

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent

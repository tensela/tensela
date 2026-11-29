; The installer of Tensela for Windows (Inno Setup 7). Built by tools/build_windows.py from the portable folder,
; which gives the values below with /D:
;
;   ISCC /DVersion=0.9.5 /DVersionNumbers=0.9.5.0 /DSource=<the folder> /DOutput=<where> /DIconApp=<tensela.ico>
;        /DIconFile=<tensela-file.ico> tensela.iss
;
; For this person only by default (%LOCALAPPDATA%\Programs\Tensela, without asking for an administrator: it installs
; on a computer of work too); for all the users if they choose it. A menu entry, a desktop one if asked, the .tela
; files opened with a double click and with their icon, and the uninstaller in Settings > Apps. Uninstalling leaves
; the person's things (%APPDATA%\Tensela and %LOCALAPPDATA%\Tensela): their preferences and library of groups.

[Setup]
; (The AppId never changes: it is how Windows knows a new version is the same Tensela.)
AppId={{F5B9BFFA-2D37-45A9-81B6-2DD22F65263A}
AppName=Tensela
AppVersion={#Version}
AppVerName=Tensela {#Version}
AppPublisher=Tensela
AppPublisherURL=https://tensela.com
AppSupportURL=https://github.com/tensela/tensela/issues
AppUpdatesURL=https://tensela.com/download/
AppCopyright=Victor Crespo. Free software, GPL-3.0-or-later
VersionInfoVersion={#VersionNumbers}
VersionInfoDescription=Tensela installer
DefaultDirName={autopf}\Tensela
DefaultGroupName=Tensela
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
SetupArchitecture=x64
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir={#Output}
OutputBaseFilename=Tensela-{#Version}-windows-x64-setup
SetupIconFile={#IconApp}
UninstallDisplayIcon={app}\Tensela.exe
UninstallDisplayName=Tensela {#Version}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ChangesAssociations=yes
CloseApplications=yes
ShowLanguageDialog=auto

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"

[CustomMessages]
en.ProjectFile=Tensela project
es.ProjectFile=Proyecto de Tensela

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; \
    Flags: unchecked

[InstallDelete]
; A new version over an old one: the Python of before goes whole, so nothing of it is left mixed with the new.
Type: filesandordirs; Name: "{app}\python"

[Files]
Source: "{#Source}\*"; DestDir: "{app}"; Excludes: "README.txt"; \
    Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#IconFile}"; DestDir: "{app}"; DestName: "tensela-file.ico"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\Tensela"; Filename: "{app}\Tensela.exe"
Name: "{autodesktop}\Tensela"; Filename: "{app}\Tensela.exe"; Tasks: desktopicon

[Registry]
; The .tela files: a Tensela project, with its icon, opened by Tensela (another window of it hands them over).
#define C "Software\Classes"
Root: HKA; Subkey: "{#C}\.tela"; ValueType: string; ValueData: "Tensela.Project"; Flags: uninsdeletevalue
Root: HKA; Subkey: "{#C}\.tela"; ValueType: string; ValueName: "Content Type"; ValueData: "application/x-tensela"; \
    Flags: uninsdeletevalue
Root: HKA; Subkey: "{#C}\.tela\OpenWithProgids"; ValueType: none; ValueName: "Tensela.Project"; Flags: uninsdeletevalue
Root: HKA; Subkey: "{#C}\Tensela.Project"; ValueType: string; ValueData: "{cm:ProjectFile}"; Flags: uninsdeletekey
Root: HKA; Subkey: "{#C}\Tensela.Project\DefaultIcon"; ValueType: string; ValueData: "{app}\tensela-file.ico"
Root: HKA; Subkey: "{#C}\Tensela.Project\shell\open\command"; ValueType: string; \
    ValueData: """{app}\Tensela.exe"" ""%1"""
Root: HKA; Subkey: "{#C}\Applications\Tensela.exe\SupportedTypes"; ValueType: string; ValueName: ".tela"; \
    Flags: uninsdeletekey

[Run]
Filename: "{app}\Tensela.exe"; Description: "{cm:LaunchProgram,Tensela}"; Flags: nowait postinstall skipifsilent

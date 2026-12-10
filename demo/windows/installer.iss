; Installer for QALQAN Tutor (Inno Setup 6). Built by demo/windows/build.py --installer:
;   ISCC /DSourceDir=<app folder> /DOutputDir=<out> /DOutputName=<file name> /DIconFile=<icon>
;        /DAppLabel=<release tag> installer.iss
; Per-user install: no administrator rights, shortcuts on the desktop and in the Start menu,
; removal through Settings > Apps.

#ifndef SourceDir
  #error SourceDir is not defined
#endif
#ifndef OutputDir
  #define OutputDir "."
#endif
#ifndef OutputName
  #define OutputName "QALQAN-Tutor-windows-x64-setup"
#endif
#ifndef AppLabel
  #define AppLabel "demo"
#endif

[Setup]
AppId={{6F2B7C1E-52A4-4E0B-9C3A-7A0D5E7B41C2}
AppName=QALQAN Tutor
AppVersion=1.0
AppVerName=QALQAN Tutor 1.0 ({#AppLabel})
AppPublisher=Cyber QALQAN Systems
VersionInfoVersion=1.0.0.0
DefaultDirName={autopf}\QALQAN Tutor
DisableProgramGroupPage=yes
DisableDirPage=auto
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir={#OutputDir}
OutputBaseFilename={#OutputName}
Compression=lzma2/fast
SolidCompression=no
WizardStyle=modern
UninstallDisplayName=QALQAN Tutor
UninstallDisplayIcon={app}\QALQAN Tutor.exe
AppMutex=QALQANTutorRunning
CloseApplications=yes
#ifdef IconFile
SetupIconFile={#IconFile}
#endif

[Languages]
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\QALQAN Tutor"; Filename: "{app}\QALQAN Tutor.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\QALQAN Tutor"; Filename: "{app}\QALQAN Tutor.exe"; WorkingDir: "{app}"

[Run]
Filename: "{app}\QALQAN Tutor.exe"; Description: "{cm:LaunchProgram,QALQAN Tutor}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{localappdata}\QALQAN Tutor"

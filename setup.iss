#define VFile FileOpen(SourcePath + "VERSION")
#define V FileRead(VFile)
#expr FileClose(VFile)
#ifndef Payload
#define Payload SourcePath + "dist\Editroom"
#endif
[Setup]
AppId=BrainIT.Editroom.Windows
AppName=Editroom
VersionInfoVersion={#V}.0
AppVersion={#V}
AppVerName=Editroom {#V} Preview
AppPublisher=BrainIT Consulting
AppPublisherURL=https://github.com/brainit-consulting/Editroom-Windows
DefaultDirName={localappdata}\Programs\Editroom
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
MinVersion=10.0.22000
UninstallDisplayIcon={app}\Editroom.exe
OutputDir=dist
OutputBaseFilename=Editroom-Setup-{#V}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
DisableProgramGroupPage=yes
[Tasks]
Name: desktopicon; Description: "Create a desktop shortcut"
[Files]
Source: "{#Payload}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs; Excludes: "tmp*\*"
[Icons]
Name: "{userprograms}\Editroom"; Filename: "{app}\Editroom.exe"; WorkingDir: "{app}"
Name: "{userdesktop}\Editroom"; Filename: "{app}\Editroom.exe"; WorkingDir: "{app}"; Tasks: desktopicon
[Run]
Filename: "{app}\Editroom.exe"; Description: "Open Editroom"; Flags: postinstall nowait skipifsilent
[Code]
function Available(Name: String): Boolean;
var
  Code: Integer;
begin
  Result := Exec(ExpandConstant('{sys}\where.exe'), Name, '', SW_HIDE, ewWaitUntilTerminated, Code) and (Code = 0);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Result := '';
  if not (Available('ffmpeg.exe') and Available('ffprobe.exe') and Available('ffplay.exe')) then
    Result := 'Install FFmpeg including ffmpeg, ffprobe and ffplay on PATH. Restart Setup afterward.';
end;

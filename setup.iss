#define VFile FileOpen(SourcePath + "VERSION")
#define V FileRead(VFile)
#expr FileClose(VFile)
#ifndef Payload
#define Payload SourcePath + "dist\ReelChisel"
#endif
[Setup]
SetupIconFile=ReelChisel.ico
AppId=BrainIT.Editroom.Windows
AppName=ReelChisel
VersionInfoVersion={#V}.0
AppVersion={#V}
AppVerName=ReelChisel {#V}
AppPublisher=BrainIT Consulting
AppPublisherURL=https://github.com/brainit-consulting/reelchisel
DefaultDirName={localappdata}\Programs\ReelChisel
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
MinVersion=10.0.22000
UninstallDisplayIcon={app}\ReelChisel.exe
OutputDir=dist
OutputBaseFilename=ReelChisel-Setup-{#V}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
DisableProgramGroupPage=yes
[Tasks]
Name: desktopicon; Description: "Create a desktop shortcut"
[Files]
Source: "{#Payload}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs; Excludes: "tmp*\*"
Source: "{#Payload}\agent\ReelChiselAgent.exe"; DestDir: "{app}\agent"; DestName: "EditroomAgent.exe"; Check: FileExists(ExpandConstant('{app}\agent\EditroomAgent.exe')); Flags: ignoreversion
[InstallDelete]
Type: files; Name: "{userprograms}\Editroom.lnk"
Type: files; Name: "{userdesktop}\Editroom.lnk"
Type: files; Name: "{app}\Editroom.exe"
[Icons]
Name: "{userprograms}\ReelChisel"; Filename: "{app}\ReelChisel.exe"; WorkingDir: "{app}"
Name: "{userdesktop}\ReelChisel"; Filename: "{app}\ReelChisel.exe"; WorkingDir: "{app}"; Tasks: desktopicon
[Run]
Filename: "{app}\ReelChisel.exe"; Description: "Open ReelChisel"; Flags: postinstall nowait skipifsilent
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

; Inno Setup 6.7.4+ / Windows x64. Built by build.ps1; no runtime downloads.
#ifndef AppVersion
  #error Supply AppVersion with build.ps1.
#endif
#ifndef BundleDir
  #error Supply BundleDir with build.ps1.
#endif
#ifndef ArtifactsDir
  #error Supply ArtifactsDir with build.ps1.
#endif
#define AppName "CTF Vision Mentor"
#define AppExe "CTFVisionMentor.exe"

[Setup]
AppId={{28DBA33C-FA08-4449-ACFD-117D15EB5A50}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=ctf-vision-mentor contributors
AppPublisherURL=https://github.com/pener5577/ctf-vision-mentor
AppSupportURL=https://github.com/pener5577/ctf-vision-mentor/issues
VersionInfoVersion={#AppVersion}.0
VersionInfoDescription=CTF Vision Mentor Setup
DefaultDirName={localappdata}\Programs\CTF Vision Mentor
DisableDirPage=no
UsePreviousAppDir=yes
DefaultGroupName={#AppName}
AllowNoIcons=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
WizardStyle=modern dynamic
SetupIconFile=art\mentor.ico
WizardSmallImageFile=art\wizard-small.png
WizardSmallImageFileDynamicDark=art\wizard-small.png
WizardImageFile=art\wizard.png
WizardImageFileDynamicDark=art\wizard.png
OutputDir={#ArtifactsDir}
OutputBaseFilename=ctf-vision-mentor-v{#AppVersion}-windows-x64-setup
Compression=lzma2
SolidCompression=yes
UninstallDisplayIcon={app}\{#AppExe}
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
#if FileExists(AddBackslash(CompilerPath) + "Languages\ChineseSimplified.isl")
Name: "chinesesimplified"; MessagesFile: "compiler:Languages\ChineseSimplified.isl"
#endif

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "{#BundleDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"
Name: "{userdesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: postinstall nowait skipifsilent unchecked

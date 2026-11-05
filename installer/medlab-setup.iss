; Inno Setup Script for MedLab Clinical LIMS Desktop Workstation
; Generates standalone MedLab-LIMS-Setup-v1.0.exe installer for Windows 10/11 64-bit

#define MyAppName "MedLab LIMS Enterprise"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "MedLab Technologies Pvt. Ltd."
#define MyAppURL "https://medlab.pk"
#define MyAppExeName "MedLab LIMS Enterprise.exe"

[Setup]
AppId={{9C16FBE1-6923-4151-AB6B-993B8F10D272}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={autopf}\MedLab LIMS
DisableProgramGroupPage=yes
LicenseFile=..\LICENSE.txt
OutputDir=..\dist-installer
OutputBaseFilename=MedLab-LIMS-Setup-v1.0
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\frontend\dist-electron\win-unpacked\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
; NOTE: Don't use "Flags: ignoreversion" on any shared system files

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent


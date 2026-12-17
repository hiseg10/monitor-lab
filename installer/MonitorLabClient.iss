#define MyAppName "Monitor de Laboratorio - Cliente"
#define MyAppVersion "0.4.0"
#define MyAppPublisher "Monitor Lab"
#define MyAppExeName "MonitorAgent.exe"

[Setup]
AppId={{3C2A9B77-6F1E-4D85-8A44-9E0B7D6C2026}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName=C:\Local\Programs\MonitorLabClient
DefaultGroupName={#MyAppName}
DisableDirPage=no
DisableProgramGroupPage=no
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=MonitorLabClient_Setup
SetupIconFile=..\servidor\assets\monitor.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "startupicon"; Description: "Iniciar o MonitorLab Cliente com o Windows"; GroupDescription: "Inicializacao:"

[Files]
Source: "..\dist\MonitorAgent\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\clientes\windows\scripts\definir_volume.ps1"; DestDir: "{app}\scripts"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"
Name: "{userstartup}\MonitorLab Cliente"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; IconFilename: "{app}\{#MyAppExeName}"; Tasks: startupicon

[Run]
Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Description: "Iniciar {#MyAppName} agora"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{sys}\taskkill.exe"; Parameters: "/IM {#MyAppExeName} /F"; Flags: runhidden; RunOnceId: "StopMonitorAgent"

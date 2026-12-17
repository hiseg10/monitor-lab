#define MyAppName "Monitor de Laboratorio"
#define MyAppVersion "0.3.0"
#define MyAppPublisher "Monitor Lab"
#define MyAppExeName "MonitorServer.exe"

[Setup]
AppId={{8F3B6C1E-3D7A-4B2E-9C61-2A6F0C5E2026}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName=C:\Local\Programs\MonitorLab
DefaultGroupName={#MyAppName}
DisableDirPage=no
DisableProgramGroupPage=no
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=MonitorLab_Setup
SetupIconFile=..\servidor\assets\monitor.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "Criar atalho na Area de Trabalho"; GroupDescription: "Atalhos:"
Name: "startmenuicon"; Description: "Criar atalho no Menu Iniciar"; GroupDescription: "Atalhos:"
Name: "startupicon"; Description: "Iniciar a bandeja com o Windows"; GroupDescription: "Atalhos:"; Flags: unchecked

[Files]
Source: "..\dist\MonitorServer\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\servidor\scripts\tray_monitor.ps1"; DestDir: "{app}\scripts"; Flags: ignoreversion
Source: "..\servidor\scripts\tray_monitor.vbs"; DestDir: "{app}\scripts"; Flags: ignoreversion
Source: "..\servidor\scripts\abrir_monitor.vbs"; DestDir: "{app}\scripts"; Flags: ignoreversion
Source: "..\servidor\scripts\iniciar_bandeja.bat"; DestDir: "{app}\scripts"; Flags: ignoreversion
Source: "..\servidor\scripts\limpar_monitor_antigo.ps1"; DestDir: "{app}\scripts"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{sys}\wscript.exe"; Parameters: """{app}\scripts\abrir_monitor.vbs"""; IconFilename: "{app}\{#MyAppExeName}"; Tasks: startmenuicon
Name: "{autodesktop}\{#MyAppName}"; Filename: "{sys}\wscript.exe"; Parameters: """{app}\scripts\abrir_monitor.vbs"""; IconFilename: "{app}\{#MyAppExeName}"; Tasks: desktopicon
Name: "{userstartup}\{#MyAppName}"; Filename: "{sys}\wscript.exe"; Parameters: """{app}\scripts\tray_monitor.vbs"""; IconFilename: "{app}\{#MyAppExeName}"; Tasks: startupicon

[Run]
Filename: "{sys}\wscript.exe"; Parameters: """{app}\scripts\abrir_monitor.vbs"""; Description: "Abrir {#MyAppName}"; Flags: nowait postinstall skipifsilent

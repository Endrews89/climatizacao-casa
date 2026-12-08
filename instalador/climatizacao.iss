; Instalador do Windows (Inno Setup). Gera "Instalar-Climatizacao.exe".
; Instala na pasta do usuário (não pede senha de administrador).

#define Versao GetEnv("VERSAO_APP")
#if Versao == ""
  #define Versao "1.0"
#endif

[Setup]
AppId=ClimatizacaoCasaEndrews
AppName=Climatização Casa
AppVersion={#Versao}
AppPublisher=Endrews
DefaultDirName={localappdata}\Programs\Climatizacao Casa
DefaultGroupName=Climatização Casa
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=Instalar-Climatizacao
SetupIconFile=..\assets\climatizacao.ico
UninstallDisplayIcon={app}\Climatizacao.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes

[Languages]
Name: "ptbr"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktop"; Description: "Criar atalho na Área de Trabalho"
Name: "iniciar"; Description: "Abrir o painel junto com o Windows"

[Files]
Source: "..\dist\Climatizacao\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[INI]
; versão instalada: o painel compara com a do GitHub para saber se tem atualização
Filename: "{app}\versao.ini"; Section: "app"; Key: "versao"; String: "{#Versao}"

[Icons]
Name: "{group}\Climatização Casa"; Filename: "{app}\Climatizacao.exe"
Name: "{userdesktop}\Climatização Casa"; Filename: "{app}\Climatizacao.exe"; Tasks: desktop
Name: "{userstartup}\Climatização Casa"; Filename: "{app}\Climatizacao.exe"; Tasks: iniciar

[Run]
Filename: "{app}\Climatizacao.exe"; Description: "Abrir o Climatização agora"; Flags: nowait postinstall skipifsilent
; atualização automática (instalação silenciosa): reabre o painel sozinho no fim
Filename: "{app}\Climatizacao.exe"; Flags: nowait; Check: WizardSilent

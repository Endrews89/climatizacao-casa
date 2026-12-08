; Instalador do Windows (Inno Setup). Gera "Instalar-Climatizacao.exe".
; Instala na pasta do usuário (não pede senha de administrador).

#define Versao GetEnv("VERSAO_APP")
#if Versao == ""
  #define Versao "1.0"
#endif

[Setup]
AppId=ClimatizacaoCasaEndrews
AppName=ArCasa
AppVersion={#Versao}
AppPublisher=Endrews
DefaultDirName={localappdata}\Programs\ArCasa
DefaultGroupName=ArCasa
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=Instalar-Climatizacao
SetupIconFile=..\assets\climatizacao.ico
UninstallDisplayIcon={app}\Climatizacao.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
; imagens do instalador (lateral nas telas de boas-vindas/fim, ícone no topo das outras)
WizardImageFile=imagem-lateral.bmp,imagem-lateral-2x.bmp
WizardSmallImageFile=imagem-topo.bmp,imagem-topo-2x.bmp
DisableWelcomePage=no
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
Name: "{group}\ArCasa"; Filename: "{app}\Climatizacao.exe"
Name: "{userdesktop}\ArCasa"; Filename: "{app}\Climatizacao.exe"; Tasks: desktop
Name: "{userstartup}\ArCasa"; Filename: "{app}\Climatizacao.exe"; Tasks: iniciar

[Run]
Filename: "{app}\Climatizacao.exe"; Description: "Abrir o ArCasa agora"; Flags: nowait postinstall skipifsilent
; atualização automática (instalação silenciosa): reabre o painel sozinho no fim
Filename: "{app}\Climatizacao.exe"; Flags: nowait; Check: WizardSilent

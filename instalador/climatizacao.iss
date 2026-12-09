; Instalador do Windows (Inno Setup). Gera "Instalar-Climatizacao.exe".
; Instala na pasta do usuário (não pede senha de administrador).

; versão única do ArCasa: 1ª linha de app\versao.py, no formato  VERSAO = "1.9"
#define ArqVersao FileOpen(AddBackslash(SourcePath) + "..\app\versao.py")
#define LinhaVersao FileRead(ArqVersao)
#expr FileClose(ArqVersao)
#define Versao Copy(LinhaVersao, 11, Len(LinhaVersao) - 11)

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

[Icons]
Name: "{group}\ArCasa"; Filename: "{app}\Climatizacao.exe"
Name: "{userdesktop}\ArCasa"; Filename: "{app}\Climatizacao.exe"; Tasks: desktop
Name: "{userstartup}\ArCasa"; Filename: "{app}\Climatizacao.exe"; Tasks: iniciar

[Run]
Filename: "{app}\Climatizacao.exe"; Description: "Abrir o ArCasa agora"; Flags: nowait postinstall skipifsilent
; atualização automática (instalação silenciosa): reabre o painel sozinho no fim
Filename: "{app}\Climatizacao.exe"; Flags: nowait; Check: WizardSilent

# Cria o atalho "Climatização Casa" na Área de Trabalho (para fixar na barra de tarefas)
# e pergunta se o painel deve abrir sozinho quando o Windows ligar.
$raiz   = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$python = Join-Path $raiz ".venv\Scripts\pythonw.exe"
$icone  = Join-Path $raiz "assets\climatizacao.ico"
$wsh    = New-Object -ComObject WScript.Shell

function Criar-Atalho($pasta) {
    $lnk = $wsh.CreateShortcut((Join-Path $pasta "Climatização Casa.lnk"))
    $lnk.TargetPath       = $python
    $lnk.Arguments        = "-m app.ui.painel"
    $lnk.WorkingDirectory = $raiz
    $lnk.IconLocation     = $icone
    $lnk.Description      = "Painel dos ar-condicionados"
    $lnk.Save()
}

Criar-Atalho ([Environment]::GetFolderPath("Desktop"))
Write-Host ""
Write-Host "Atalho criado na Area de Trabalho." -ForegroundColor Green

$inicializar = [Environment]::GetFolderPath("Startup")
$resp = Read-Host "Abrir o painel sozinho quando o Windows ligar? (s/n)"
if ($resp -match "^[sS]") {
    Criar-Atalho $inicializar
    Write-Host "Pronto: o painel vai abrir sozinho ao ligar o Windows." -ForegroundColor Green
} else {
    $antigo = Join-Path $inicializar "Climatização Casa.lnk"
    if (Test-Path $antigo) { Remove-Item $antigo; Write-Host "O painel nao abre mais sozinho com o Windows." }
}
Write-Host "Para fixar: botao direito no atalho > Mostrar mais opcoes > Fixar na barra de tarefas."
Write-Host ""

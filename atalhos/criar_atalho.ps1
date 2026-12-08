# Cria o atalho "Climatização Casa" na Área de Trabalho (para fixar na barra de tarefas)
$raiz   = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$python = Join-Path $raiz ".venv\Scripts\pythonw.exe"
$icone  = Join-Path $raiz "assets\climatizacao.ico"
$wsh    = New-Object -ComObject WScript.Shell
$lnk    = $wsh.CreateShortcut((Join-Path ([Environment]::GetFolderPath("Desktop")) "Climatização Casa.lnk"))
$lnk.TargetPath       = $python
$lnk.Arguments        = "-m app.ui.painel"
$lnk.WorkingDirectory = $raiz
$lnk.IconLocation     = $icone
$lnk.Description      = "Painel dos ar-condicionados"
$lnk.Save()
Write-Host ""
Write-Host "Atalho criado na Area de Trabalho." -ForegroundColor Green
Write-Host "Para fixar: botao direito no atalho > Mostrar mais opcoes > Fixar na barra de tarefas."
Write-Host ""

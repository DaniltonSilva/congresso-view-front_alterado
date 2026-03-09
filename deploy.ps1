# deploy.ps1
$ErrorActionPreference = "Stop"

# ===== CONFIG =====
$ProjectPath = "C:\Users\danil\py_danilton\var\www\viewcongresso"
$User = "root"
$HostName = "168.231.95.147"
$RemoteDir = "/var/www/viewcongresso"
$RemoteArchive = "/root/viewcongresso.tar.gz"

Write-Host "[deploy] Indo para $ProjectPath"
Set-Location $ProjectPath

# ===== CREATE ARCHIVE (tar.gz) =====
$localArchive = Join-Path $env:TEMP "viewcongresso.tar.gz"
if (Test-Path $localArchive) { Remove-Item $localArchive -Force }

Write-Host "[deploy] Gerando pacote: $localArchive"

# Exclui coisas que não devem subir
# (ajuste se você quiser manter ou remover mais)
tar -czf $localArchive `
  --exclude=".env" `
  --exclude=".env.prod" `
  --exclude="media" `
  --exclude="staticfiles" `
  --exclude="venv" `
  --exclude="__pycache__" `
  --exclude="*.pyc" `
  --exclude=".git" `
  --exclude=".vscode" `
  .

if (!(Test-Path $localArchive)) { throw "Falhou ao gerar o tar.gz" }

# ===== UPLOAD =====
Write-Host "[deploy] Enviando arquivo para o VPS..."
scp $localArchive "$User@$HostName`:$RemoteArchive"

# ===== REMOTE UNPACK =====
Write-Host "[deploy] Descompactando no VPS e substituindo conteúdo..."
ssh "$User@$HostName" "mkdir -p $RemoteDir && rm -rf $RemoteDir/* && tar -xzf $RemoteArchive -C $RemoteDir && rm -f $RemoteArchive"

Write-Host "[deploy][OK] Código sincronizado no VPS em $RemoteDir"
Write-Host "[deploy] Próximo passo no VPS: cd $RemoteDir && ./deploy.sh"
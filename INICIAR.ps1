$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) { throw 'Instala Docker Desktop y reinicia PowerShell.' }
docker info --format '{{.ServerVersion}}'
if ($LASTEXITCODE -ne 0) { throw 'Abre Docker Desktop y espera que el motor Linux esté operativo.' }
if (-not (Test-Path '.env')) { Set-Content -Encoding ascii '.env' ('DB_PASSWORD=' + [guid]::NewGuid().ToString('N')) }
if (-not (Test-Path 'odoo.conf')) {
  $key = [guid]::NewGuid().ToString('N')
  (Get-Content -Raw 'odoo.conf.example').Replace('CAMBIAR_POR_OTRA_CLAVE_ALEATORIA', $key) | Set-Content -Encoding ascii 'odoo.conf'
}
if ((Get-Content -Raw '.env') -match 'CAMBIAR_' -or (Get-Content -Raw 'odoo.conf') -match 'CAMBIAR_') { throw 'Sustituye las claves de ejemplo antes de continuar.' }
docker compose config --quiet
if ($LASTEXITCODE -ne 0) { throw 'Configuración de Compose inválida.' }
docker compose up -d
if ($LASTEXITCODE -ne 0) { throw 'No se pudo iniciar. Revisa docker compose logs --tail=100.' }
docker compose ps
Write-Host 'Abre http://localhost:8069 cuando Odoo esté listo. Sigue README.md.'
Write-Host 'La clave maestra de Odoo está en odoo.conf (admin_passwd). No la compartas.'

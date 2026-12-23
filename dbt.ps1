# Carrega o .env e chama o dbt do ambiente virtual. Ex.: .\dbt.ps1 build
Set-Location $PSScriptRoot

Get-Content .env | Where-Object { $_ -match '^\s*[^#\s][^=]*=' } | ForEach-Object {
    $chave, $valor = $_ -split '=', 2
    Set-Item -Path "env:$($chave.Trim())" -Value $valor.Trim()
}

if (-not (Test-Path profiles.yml)) { Copy-Item profiles.yml.example profiles.yml }

& .\.venv\Scripts\dbt.exe @args --profiles-dir .
exit $LASTEXITCODE

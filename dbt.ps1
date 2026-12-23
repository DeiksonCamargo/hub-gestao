# Carrega o .env e chama o dbt do ambiente virtual. Ex.: .\dbt.ps1 build
Set-Location $PSScriptRoot

Get-Content .env | Where-Object { $_ -match '^\s*[^#\s][^=]*=' } | ForEach-Object {
    $chave, $valor = $_ -split '=', 2
    Set-Item -Path "env:$($chave.Trim())" -Value $valor.Trim()
}

if (-not (Test-Path profiles.yml)) { Copy-Item profiles.yml.example profiles.yml }

# evita erro ao escrever acentos quando a saída vai para um arquivo
$env:PYTHONUTF8 = '1'

& .\.venv\Scripts\dbt.exe @args --profiles-dir .
exit $LASTEXITCODE

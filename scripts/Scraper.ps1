# JeanCarloEM - https://github.com/jcempro/retrodata - RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ - Sem garantia.
$ErrorActionPreference = 'Stop'
$entrada = Join-Path $PSScriptRoot 'scraper.py'
$sonda = 'import sys;sys.exit(not ((3,11)<=sys.version_info[:2]<=(3,14)))'
foreach ($nome in @('python.exe','py.exe','python3.exe')) {
    $programa = Get-Command $nome -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if (!$programa -or $programa.Source -like '*\WindowsApps\*') {continue}
    & $programa.Source -I -B -c $sonda
    if ($LASTEXITCODE -eq 0) {
        & $programa.Source -I -B -X utf8 $entrada @args
        exit $LASTEXITCODE
    }
}
# Fallback x64 portatil. Somente o executavel verificado e extraido.
if ($env:PROCESSOR_ARCHITECTURE -ne 'AMD64') {throw 'Requer Python 3.11 a 3.14 ou Windows x64'}
$local = Join-Path (Split-Path -Parent $PSScriptRoot) '.retrodata-local'
$privado = Join-Path $local 'python-portatil'
foreach ($dir in @($local,$privado)) {
    if (!(Test-Path -LiteralPath $dir)) {New-Item -ItemType Directory -Path $dir | Out-Null}
    if (((Get-Item -LiteralPath $dir).Attributes -band [IO.FileAttributes]::ReparsePoint) -or (Test-Path -LiteralPath (Join-Path $dir '.git'))) {throw 'Diretorio externo'}
}
$env:UV_CACHE_DIR = Join-Path $privado 'cache'
$env:UV_PYTHON_INSTALL_DIR = Join-Path $privado 'python'
$wheel = Join-Path $privado 'uv-0.14.0.whl'
$hash = 'bf2aa77b0798ddc74520593c4a89f37deca603761eec08a792587a934f42ecb3'
$url = 'https://files.pythonhosted.org/packages/bf/58/06a44d31faa6c149eb8ff52b5f8788a1a7ab49a99600d648c49c96d0f53d/uv-0.14.0-py3-none-win_amd64.whl'
function Test-RetrodataPackage([string]$arquivo) {
    if (!(Test-Path -LiteralPath $arquivo -PathType Leaf)) {return $false}
    $leitor = [IO.File]::OpenRead($arquivo)
    $algoritmo = [Security.Cryptography.SHA256]::Create()
    try {
        return ([BitConverter]::ToString($algoritmo.ComputeHash($leitor))).Replace('-','') -eq $hash
    } finally {
        $leitor.Dispose()
        $algoritmo.Dispose()
    }
}
if (!(Test-RetrodataPackage $wheel)) {
    $tmp = Join-Path $privado (([Guid]::NewGuid().ToString())+'.whl')
    $ProgressPreference = 'SilentlyContinue'
    try {
        try {
            Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $tmp -TimeoutSec 150
        } catch {
            & "$env:SystemRoot\System32\curl.exe" --fail --retry 2 --max-time 150 -o $tmp $url
        }
        if (!(Test-RetrodataPackage $tmp)) {throw 'Pacote uv divergente'}
        if (Test-Path -LiteralPath $wheel) {
            Move-Item -LiteralPath $wheel -Destination ($tmp+'.anterior')
        }
        Move-Item -LiteralPath $tmp -Destination $wheel
    } finally {
        if (Test-Path -LiteralPath $tmp) {Remove-Item -LiteralPath $tmp}
    }
}
Add-Type -AssemblyName System.IO.Compression.FileSystem
$zip = [IO.Compression.ZipFile]::OpenRead($wheel)
$uv = Join-Path $privado (([Guid]::NewGuid().ToString())+'.exe')
try {
    $exe = @($zip.Entries | Where-Object Name -eq 'uv.exe')
    if ($exe.Count -ne 1) {throw 'Pacote uv invalido'}
    [IO.Compression.ZipFileExtensions]::ExtractToFile($exe[0],$uv)
    $pasta = Join-Path $env:UV_PYTHON_INSTALL_DIR 'cpython-3.12.16-windows-x86_64-none'
    $python = Join-Path $pasta 'python.exe'
    if (!(Test-Path -LiteralPath $python)) {
        & $uv --no-config python install --no-bin --no-registry 3.12.16
        if (!(Test-Path -LiteralPath $python)) {throw 'Python portatil indisponivel'}
    }
    foreach ($caminho in @($env:UV_PYTHON_INSTALL_DIR,$pasta,$python)) {
        if ((Get-Item -LiteralPath $caminho).Attributes -band [IO.FileAttributes]::ReparsePoint) {throw 'Caminho externo'}
    }
    # exFAT nao cria o alias de versao menor. Validar o executavel real.
    & $python -I -B -c "import sys,venv,ssl;sys.exit(sys.version_info[:3]!=(3,12,16))"
    if ($LASTEXITCODE -ne 0) {throw 'Falha na verificacao do Python portatil'}
    & $python -I -B -X utf8 $entrada @args
    $codigo = $LASTEXITCODE
} finally {
    $zip.Dispose()
    if (Test-Path -LiteralPath $uv) {Remove-Item -LiteralPath $uv}
}
exit $codigo

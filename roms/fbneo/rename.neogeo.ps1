<#
.SYNOPSIS
    Adiciona um sufixo personalizado ao nome base de arquivos específicos recursivamente.

.DESCRIPTION
    Este script procura recursivamente por arquivos .zip, .7z, .cp2 e .mvs no diretório atual
    e adiciona um sufixo especificado pelo usuário ao nome base de cada arquivo.
    Os espaços nas bordas do sufixo são MANTIDOS conforme informado.

.PARAMETER Sufixo
    String que será adicionada ao nome base dos arquivos (espaços nas bordas são mantidos)

.EXAMPLE
    .\AddSuffixToFiles.ps1 -Sufixo "_backup"
    .\AddSuffixToFiles.ps1 -Sufixo " backup "   # Espaços serão mantidos
    .\AddSuffixToFiles.ps1 -Sufixo " final "    # Espaços nas bordas são preservados
#>

[CmdletBinding()]
param(
    [Parameter(Mandatory = $true, HelpMessage = "Informe o sufixo a ser adicionado")]
    [AllowEmptyString()]
    [string]$Sufixo,

    [Parameter(Mandatory = $false)]
    [ValidateScript({ Test-Path $_ -PathType Container })]
    [string]$DiretorioBase = ".",

    [Parameter(Mandatory = $false)]
    [switch]$WhatIf,

    [Parameter(Mandatory = $false)]
    [switch]$Confirmar
)

# Configuração de segurança
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

# NÃO remove espaços - mantém exatamente como foi passado
$SufixoOriginal = $Sufixo

# Função para validar caracteres inválidos no sufixo (espaços são permitidos)
function Test-ValidSuffix {
    param([string]$Suffix)

    # Permite sufixo vazio? (se quiser permitir, mude aqui)
    if ($Suffix -eq "") {
        Write-Error "Sufixo não pode ser vazio"
        return $false
    }

    # Caracteres inválidos (espaços NÃO estão na lista - são permitidos)
    $invalidChars = '[<>:"/\|?*]'
    if ($Suffix -match $invalidChars) {
        Write-Error "O sufixo contém caracteres inválidos para nomes de arquivo: $Suffix"
        return $false
    }

    return $true
}

# Função para validar permissões de gravação
function Test-WritePermission {
    param([string]$Path)

    try {
        $testFile = Join-Path $Path "test_$(Get-Random).tmp"
        New-Item -Path $testFile -ItemType File -Force -ErrorAction Stop | Out-Null
        Remove-Item -Path $testFile -Force -ErrorAction Stop
        return $true
    }
    catch {
        return $false
    }
}

# Função principal para renomear arquivos
function Rename-FileWithSuffix {
    param(
        [string]$FilePath,
        [string]$Suffix,
        [switch]$WhatIf,
        [switch]$Confirm
    )

    try {
        $directory = Split-Path $FilePath -Parent
        $filename = Split-Path $FilePath -Leaf
        $basename = [System.IO.Path]::GetFileNameWithoutExtension($filename)
        $extension = [System.IO.Path]::GetExtension($filename)

        # Verifica se o sufixo já existe no nome (incluindo espaços)
        if ($basename -match [regex]::Escape($Suffix) + "$") {
            Write-Warning "Arquivo já possui o sufixo: $filename"
            return $false
        }

        $newBasename = $basename + $Suffix
        $newFilename = $newBasename + $extension
        $newPath = Join-Path $directory $newFilename

        # Verifica se o arquivo de destino já existe
        if (Test-Path $newPath) {
            Write-Error "Arquivo destino já existe: $newFilename"
            return $false
        }

        # Executa a renomeação
        if ($WhatIf) {
            Write-Host "[WHATIF] Renomeando: '$filename' -> '$newFilename'" -ForegroundColor Yellow
            return $true
        }

        if ($Confirm) {
            $response = Read-Host "Renomear '$filename' para '$newFilename'? (S/N)"
            if ($response -ne 'S') {
                Write-Host "Pulado: $filename" -ForegroundColor Gray
                return $false
            }
        }

        Rename-Item -Path $FilePath -NewName $newFilename -ErrorAction Stop
        Write-Host "Renomeado: '$filename' -> '$newFilename'" -ForegroundColor Green
        return $true

    }
    catch {
        Write-Error "Erro ao processar '$FilePath': $($_.Exception.Message)"
        return $false
    }
}

# Início do script
try {
    Write-Host "=== SCRIPT DE RENOMEAÇÃO DE ARQUIVOS ===" -ForegroundColor Cyan
    Write-Host "Diretório base: $((Get-Item $DiretorioBase).FullName)"
    Write-Host "Sufixo a adicionar: '$Sufixo'"  # Mostra entre aspas para evidenciar espaços

    # Validações iniciais
    if (-not (Test-ValidSuffix -Suffix $Sufixo)) {
        throw "Sufixo inválido."
    }

    # Verifica permissão de gravação no diretório base
    if (-not (Test-WritePermission -Path $DiretorioBase)) {
        throw "Sem permissão de gravação no diretório: $DiretorioBase"
    }

    # Define as extensões a serem procuradas
    $extensoes = @('*.zip', '*.7z', '*.cp2', '*.mvs')

    # Arrays para estatísticas
    $arquivosEncontrados = @()
    $arquivosRenomeados = 0
    $arquivosErro = 0

    # Procura os arquivos recursivamente
    Write-Host "`nProcurando arquivos..." -ForegroundColor Yellow

    foreach ($ext in $extensoes) {
        $arquivosEncontrados += Get-ChildItem -Path $DiretorioBase -Filter $ext -Recurse -File -ErrorAction SilentlyContinue
    }

    $totalArquivos = $arquivosEncontrados.Count

    if ($totalArquivos -eq 0) {
        Write-Host "Nenhum arquivo encontrado com as extensões especificadas." -ForegroundColor Yellow
        exit 0
    }

    Write-Host "Encontrados $totalArquivos arquivos para processar." -ForegroundColor Yellow

    if ($WhatIf) {
        Write-Host "`nModo SIMULAÇÃO (WhatIf) ativado. Nenhuma alteração será feita." -ForegroundColor Cyan
    }

    if ($Confirm) {
        Write-Host "Modo CONFIRMAÇÃO ativado. Você será consultado para cada arquivo." -ForegroundColor Cyan
    }

    # Processa cada arquivo
    Write-Host "`nProcessando arquivos..." -ForegroundColor Yellow

    foreach ($arquivo in $arquivosEncontrados) {
        $resultado = Rename-FileWithSuffix -FilePath $arquivo.FullName -Suffix $Sufixo -WhatIf:$WhatIf -Confirm:$Confirm

        if ($resultado -eq $true) {
            $arquivosRenomeados++
        }
        elseif ($resultado -eq $false -and $? -eq $false) {
            $arquivosErro++
        }
    }

    # Exibe estatísticas finais
    Write-Host "`n=== RESUMO FINAL ===" -ForegroundColor Cyan
    Write-Host "Total de arquivos encontrados: $totalArquivos"
    Write-Host "Arquivos renomeados com sucesso: $arquivosRenomeados" -ForegroundColor Green
    Write-Host "Arquivos com erro/skipped: $arquivosErro" -ForegroundColor Red

    if ($WhatIf) {
        Write-Host "`n* Modo simulação ativado - Nenhuma alteração foi aplicada." -ForegroundColor Yellow
    }

}
catch {
    Write-Error "ERRO FATAL: $($_.Exception.Message)"
    exit 1
}

Write-Host "`nScript concluído." -ForegroundColor Gray
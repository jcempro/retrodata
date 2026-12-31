#!/usr/bin/env pwsh
# shellcheck shell=powershell
# encoding: utf-8
# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso sob licença, sem garantia.
# FT-002 · F01–F02. A lista unitária mantém o mesmo tipo da lista múltipla.

<#
.SYNOPSIS
  Varre recursivamente o diretório atual em busca de ROMs contendo "(br)"
  no basename (case-insensitive) e gera/atualiza o arquivo "brs.json".

.DESCRIPTION
  - Compatível com:
      * Windows PowerShell 5.1
      * PowerShell 7.4+

  - Sem parâmetros atualiza o índice. -VerifyOnly e -WhatIf fazem simulação.
  - O script SEMPRE opera a partir do diretório onde o próprio script está localizado.
  - O script IGNORA:
      * o próprio brs.json
      * arquivos .ps1
      * Acesso incompleto interrompe a operação.
      * links simbólicos problemáticos/reentrantes

  - Estrutura do JSON:
      {
        "subdir": {
          "folder": {
            "arquivos": [
              "Nome do Jogo"
            ]
          }
        }
      }

  - Regras:
      * diretórios => objetos JSON
      * arquivos => lista "arquivos"
      * cada item da lista contém:
          - nome limpo
          - sem extensão
          - truncado antes do primeiro marcador:
              "[" ou "("
      * "(br)" é detectado no basename original
      * detecção é case-insensitive

  - O script é resiliente:
      * trata exceções individualmente
      * mantém logs visíveis
      * evita corrupção do JSON
      * evita duplicações
      * ordena resultados
      * preserva Unicode

.NOTES
  O script NÃO aceita ser usado como biblioteca/importado.
#>

[CmdletBinding(SupportsShouldProcess)]
param([switch]$VerifyOnly)

Set-StrictMode -Version 2

$ErrorActionPreference = 'Stop'

# ============================================================================
# HARDENING / COMPATIBILIDADE
# ============================================================================

try {
  chcp 65001 > $null
}
catch {}

try {
  [Console]::InputEncoding = [System.Text.UTF8Encoding]::new($false)
  [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
}
catch {}

try {
  $OutputEncoding = [System.Text.UTF8Encoding]::new($false)
}
catch {}

# ============================================================================
# LOCALIZAÇÃO DO SCRIPT
# ============================================================================

function Get-ScriptRoot {
  try {

    if ($PSScriptRoot) {
      return $PSScriptRoot
    }

    if ($MyInvocation.MyCommand.Path) {
      return (Split-Path -LiteralPath $MyInvocation.MyCommand.Path -Parent)
    }

    return (Get-Location).Path

  }
  catch {
    Write-Host "[FATAL] Falha ao resolver diretório do script: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
  }
}

$ScriptRoot = Get-ScriptRoot

# ============================================================================
# CONFIGURAÇÃO
# ============================================================================

$JsonPath = Join-Path $ScriptRoot 'brs.json'

# Extensões típicas de ROM/imagem compactada
# (normalizadas para lower-case)
$AllowedExtensions = @(
  '.7z',
  '.sha256',
  '.zip',
  '.rar',
  '.chd',
  '.cue',
  '.iso',
  '.bin',
  '.img',
  '.mdf',
  '.nrg',
  '.ccd',
  '.sub',
  '.toc',
  '.pbp',
  '.cso',
  '.gdi',
  '.rvz',
  '.wbfs',
  '.wia',
  '.elf',
  '.smc',
  '.sfc',
  '.nes',
  '.fds',
  '.gba',
  '.gb',
  '.gbc',
  '.nds',
  '.3ds',
  '.n64',
  '.z64',
  '.v64',
  '.a26',
  '.sms',
  '.gg',
  '.gen',
  '.md',
  '.32x',
  '.pce',
  '.sgx',
  '.ws',
  '.wsc',
  '.ngp',
  '.ngc',
  '.m3u',
  '.pc'
)

# ============================================================================
# LOG
# ============================================================================

function Write-Log {
  param(
    [ValidateSet('INFO', 'WARN', 'ERROR', 'OK')]
    [string] $Level,

    [string] $Message
  )

  $color = switch ($Level) {
    'INFO' { 'Cyan' }
    'WARN' { 'Yellow' }
    'ERROR' { 'Red' }
    'OK' { 'Green' }
    default { 'White' }
  }

  Write-Host "[$Level] $Message" -ForegroundColor $color
}

# ============================================================================
# NORMALIZAÇÃO DE NOME
# ============================================================================

function Get-CleanGameName {
  param(
    [Parameter(Mandatory)]
    [string] $BaseName
  )

  try {

    $name = $BaseName

    # Remove a partir do primeiro:
    # [
    # (
    #
    # Ex:
    #   Zelda (BR) [Hack]
    #   Dr. Mario (BR)
    #
    # Resultado:
    #   Zelda
    #   Dr. Mario

    $match = [regex]::Match($name, '^[^\[\(]+')

    if ($match.Success) {
      $name = $match.Value
    }

    # Sanitização final
    $name = $name.Trim()

    # Colapsa espaços múltiplos
    $name = ($name -replace '\s+', ' ').Trim()

    if ([string]::IsNullOrWhiteSpace($name)) {
      return $null
    }

    return $name

  }
  catch {
    Write-Log ERROR "Falha ao limpar nome '$BaseName': $($_.Exception.Message)"
    return $null
  }
}

# ============================================================================
# CRIA NÓ DE DIRETÓRIO
# ============================================================================

function Ensure-DirectoryNode {
  param(
    [hashtable] $Root,
    [string[]]  $Segments
  )

  $current = $Root

  foreach ($segment in $Segments) {

    if (-not $current.ContainsKey($segment)) {
      $current[$segment] = @{}
    }

    if (-not ($current[$segment] -is [hashtable])) {
      $current[$segment] = @{}
    }

    $current = $current[$segment]
  }

  return $current
}

# ============================================================================
# ENUMERAÇÃO SEGURA
# ============================================================================

# Percorre sistemas reais e interrompe em erro de acesso.
# O índice nunca recebe uma tradução deduzida de um hash sem o arquivo.
function Get-SafeFiles {
  param([Parameter(Mandatory)][string] $Root)
  $pendentes = [Collections.Generic.Stack[string]]::new()
  foreach ($sistema in Get-ChildItem -LiteralPath $Root -Directory -Force -ErrorAction Stop) {
    if ($sistema.Attributes -band [IO.FileAttributes]::ReparsePoint) { continue }
    if (Test-Path -LiteralPath (Join-Path $sistema.FullName 'gamelist.xml') -PathType Leaf) {
      $pendentes.Push($sistema.FullName)
    }
  }
  if (-not $pendentes.Count) { throw 'Nenhum sistema com catálogo. Índice preservado.' }
  while ($pendentes.Count) {
    $pasta = $pendentes.Pop()
    if (Test-Path -LiteralPath (Join-Path $pasta '.git')) { throw "Raiz aninhada: $pasta" }
    $relativa = [IO.Path]::GetRelativePath($Root, $pasta) -split '[\\/]'
    $windows = $relativa[0] -eq 'windows'
    foreach ($item in Get-ChildItem -LiteralPath $pasta -Force -ErrorAction Stop) {
      if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { continue }
      if ($windows -and (($item.PSIsContainer -and $relativa.Count -ge 2) -or
          (-not $item.PSIsContainer -and $item.Extension -ne '.pc'))) { continue }
      if ($item.PSIsContainer) {
        if ($item.Name -notmatch '^(media|decorations|overlay|bezels|recycle.*|\.ffs_tmp|temp|tmp)$') {
          $pendentes.Push($item.FullName)
        }
      }
      elseif ($item.Extension -ne '.sha256' -and $item.Extension -in $AllowedExtensions -and
              -not ($item.Attributes -band [IO.FileAttributes]::Temporary)) {
        $item
      }
    }
  }
}

# ============================================================================
# ESTRUTURA BASE
# ============================================================================

$Index = @{}

# ============================================================================
# PROCESSAMENTO
# ============================================================================

Write-Log INFO "Diretório raiz: $ScriptRoot"
Write-Log INFO "Iniciando varredura..."

[int] $MatchedFiles = 0

foreach ($file in (Get-SafeFiles -Root $ScriptRoot)) {

  # Ignora qualquer diretório "media"
  if (
    $file.FullName -match '(?i)[\\\/](media|decorations|overlay|bezels|Recycle[^\\\/]*)[\\\/]'
  ) {
    continue
  }  

  # Ignora diretórios temporários/problemáticos
  if (
    $file.FullName -match '(?i)[\\\/](recyclebin~|\.ffs_tmp|temp|tmp)[\\\/]'
  ) {
    continue
  }      


  try {

    # --------------------------------------------------------------------
    # IGNORA .PS1
    # --------------------------------------------------------------------

    if ($file.Extension -match '^(?i)\.ps1$') {
      continue
    }

    # --------------------------------------------------------------------
    # IGNORA O JSON
    # --------------------------------------------------------------------

    if ($file.FullName -eq $JsonPath) {
      continue
    }

    # --------------------------------------------------------------------
    # FILTRO DE EXTENSÃO
    # --------------------------------------------------------------------

    $ext = $file.Extension.ToLowerInvariant()

    if ($AllowedExtensions -notcontains $ext) {
      continue
    }

    # --------------------------------------------------------------------
    # DETECÇÃO REGIONAL BRASIL
    # --------------------------------------------------------------------

    $normalizedBaseName = $file.BaseName

    # FIX-BUG: .sha256 pode encapsular nome regionalizado
    if ($file.Extension -ieq '.sha256') {
      $normalizedBaseName = [System.IO.Path]::GetFileNameWithoutExtension(
        $normalizedBaseName
      )
    }

    # FIX-BUG: regex regional tolerante e determinístico
    $IsBrazil = (
      $normalizedBaseName -match '(?i)(?:^|[\s\[\(\._-])(br|pt-br|brazil|brasil|portuguese)(?:$|[\s\]\)\._-])'
    )

    if (-not $IsBrazil) {
      continue
    }

    # --------------------------------------------------------------------
    # NOME LIMPO
    # --------------------------------------------------------------------

    $base = $file.BaseName
    while ([IO.Path]::GetExtension($base) -in $AllowedExtensions) {
      $base = [IO.Path]::GetFileNameWithoutExtension($base)
    }
    $cleanName = Get-CleanGameName -BaseName $base

    if ([string]::IsNullOrWhiteSpace($cleanName)) {
      Write-Log WARN "Nome inválido ignorado: $($file.FullName)"
      continue
    }

    # --------------------------------------------------------------------
    # PATH RELATIVO (BLINDADO)
    # --------------------------------------------------------------------

    $relativeDir = ''

    try {

      $parentDir = [System.IO.Path]::GetDirectoryName($file.FullName)

      if ([string]::IsNullOrWhiteSpace($parentDir)) {
        Write-Log WARN "Diretório pai inválido: $($file.FullName)"
        continue
      }

      $rootNormalized = [System.IO.Path]::GetFullPath($ScriptRoot)
      $dirNormalized = [System.IO.Path]::GetFullPath($parentDir)

      # Normaliza separador final
      if (
        -not $rootNormalized.EndsWith(
          [System.IO.Path]::DirectorySeparatorChar.ToString()
        )
      ) {
        $rootNormalized += [System.IO.Path]::DirectorySeparatorChar
      }

      # Comparação case-insensitive compatível PS5.1
      $belongsToRoot = (
        $dirNormalized.ToLowerInvariant().StartsWith(
          $rootNormalized.ToLowerInvariant()
        )
      )

      if (-not $belongsToRoot) {
        Write-Log WARN "Arquivo fora da raiz ignorado: $($file.FullName)"
        continue
      }

      $relativeDir = $dirNormalized.Substring($rootNormalized.Length)

    }
    catch {

      throw (
        "Falha ao calcular path relativo: " +
        $file.FullName +
        " :: " +
        $_.Exception.Message
      )

      continue
    }

    # Normalização final
    $relativeDir = $relativeDir `
      -replace '^[\\\/]+', '' `
      -replace '[\\\/]+$', ''

    $relativeDir = $relativeDir.Trim()

    # --------------------------------------------------------------------
    # SEGMENTOS
    # --------------------------------------------------------------------

    $segments = @()

    if (-not [string]::IsNullOrWhiteSpace($relativeDir)) {

      $segments = $relativeDir `
        -split '[\\/]+' `
      | Where-Object {
        -not [string]::IsNullOrWhiteSpace($_)
      }
    }

    # --------------------------------------------------------------------
    # NAVEGA/CRIA HIERARQUIA
    # --------------------------------------------------------------------

    $node = Ensure-DirectoryNode `
      -Root $Index `
      -Segments $segments

    # --------------------------------------------------------------------
    # CRIA LISTA
    # --------------------------------------------------------------------

    if (-not $node.ContainsKey('arquivos')) {
      $node['arquivos'] = New-Object System.Collections.ArrayList
    }

    # --------------------------------------------------------------------
    # EVITA DUPLICAÇÃO
    # --------------------------------------------------------------------

    if ($node['arquivos'] -notcontains $cleanName) {
      [void] $node['arquivos'].Add($cleanName)
      $MatchedFiles++
    }

    Write-Log OK "Indexado: $cleanName"

  }
  catch {
    throw "Erro ao processar $($file.FullName): $($_.Exception.Message)"
  }
}

# ============================================================================
# ORDENAÇÃO RECURSIVA
# ============================================================================

function Convert-ToOrderedStructure {
  param(
    [Parameter(Mandatory)]
    $Node
  )

  if ($Node -is [System.Collections.IList]) {

    return ,@(
      $Node |
      Sort-Object -Unique
    )
  }

  if ($Node -is [hashtable]) {

    $ordered = [ordered]@{}

    foreach ($key in ($Node.Keys | Sort-Object)) {
      $ordered[$key] = Convert-ToOrderedStructure $Node[$key]
    }

    return $ordered
  }

  return $Node
}

# Recusa também a perda de uma subpasta ou de um título, mesmo quando
# o sistema continua presente. Aceita o formato escalar de índices antigos.
function Test-IndexRetention {
  param([hashtable]$Anterior, [hashtable]$Atual, [string]$Pasta)
  foreach ($chave in $Anterior.Keys) {
    if (-not $Atual.ContainsKey($chave)) { throw "Índice incompleto em $Pasta/$chave" }
    if ($chave -eq 'arquivos') {
      foreach ($titulo in @($Anterior[$chave])) {
        if ($titulo -notin $Atual[$chave]) { throw "Título ausente em $Pasta - $titulo" }
      }
    } else {
      Test-IndexRetention $Anterior[$chave] $Atual[$chave] "$Pasta/$chave"
    }
  }
}

$OrderedIndex = Convert-ToOrderedStructure $Index
$tempFile = $null

# ============================================================================
# SERIALIZAÇÃO JSON
# ============================================================================

try {

  $json = $OrderedIndex | ConvertTo-Json -Depth 100

  # ------------------------------------------------------------------------
  # FORMATAÇÃO JSON LIMPA (2 espaços)
  # ------------------------------------------------------------------------

  try {

    $parsedJson = $json | ConvertFrom-Json

    $json = (
      $parsedJson |
      ConvertTo-Json -Depth 100
    )

    # ConvertTo-Json usa 2 espaços por nível no PowerShell
    # Apenas normaliza EOL e remove trailing spaces

    $json = (
      $json `
        -split "`r?`n" `
    | ForEach-Object {
        $_.TrimEnd()
      }
    ) -join "`n"

    # newline final POSIX-friendly
    $json += "`n"

  }
  catch {
    Write-Log WARN "Falha ao reformatar JSON: $($_.Exception.Message)"
  }

  # Escrita atômica
  if (-not $MatchedFiles -and (Test-Path -LiteralPath $JsonPath)) {
    throw 'Nenhum título localizado. Índice anterior preservado.'
  }
  if ((Test-Path -LiteralPath $JsonPath) -and
      [IO.File]::ReadAllText($JsonPath).Replace("`r`n","`n") -ceq $json) {
    Write-Log OK 'Índice já atualizado.'
    exit 0
  }
  # Uma sincronização parcial não retira sistemas inteiros do índice.
  if (Test-Path -LiteralPath $JsonPath) {
    $anterior = Get-Content -LiteralPath $JsonPath -Raw -Encoding UTF8 | ConvertFrom-Json -AsHashtable
    Test-IndexRetention $anterior $Index 'roms'
  }
  if ($VerifyOnly -or -not $PSCmdlet.ShouldProcess($JsonPath, 'Atualizar índice BR')) { exit 0 }
  $tempFile = "$JsonPath.$([guid]::NewGuid()).tmp"

  [System.IO.File]::WriteAllText(
    $tempFile,
    $json,
    [System.Text.UTF8Encoding]::new($false)
  )

  Move-Item `
    -LiteralPath $tempFile `
    -Destination $JsonPath `
    -Force

  Write-Log OK "JSON salvo: $JsonPath"
  Write-Log OK "Total indexado: $MatchedFiles"

}
catch {

  Write-Log ERROR "Falha ao salvar JSON: $($_.Exception.Message)"

  try {

    if ($tempFile -and (Test-Path -LiteralPath $tempFile)) {
      Remove-Item -LiteralPath $tempFile -Force -ErrorAction SilentlyContinue
    }

  }
  catch {}

  exit 1
}

Write-Log INFO "Processo concluído."
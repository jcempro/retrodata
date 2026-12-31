#!/bin/bash
# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso sob licença, sem garantia.
: <<'SHELLDOC'
===============================================================================
windows.launcher.sh — Runtime de Compatibilidade para Jogos Windows (Batocera)
===============================================================================

Permissões explícitas no ambiente para fontes confiáveis
RETRODATA_ALLOW_CONFIG=1 (config.sh), RETRODATA_ALLOW_REG=1 (install*.reg)
e RETRODATA_ALLOW_DEPS=1 (Winetricks e teste de rede). Padrão desativado.

DESCRIÇÃO GERAL
---------------
Este script implementa um launcher robusto para execução de jogos Windows no
Batocera utilizando Wine (ou compatível), com foco em:

  - Execução determinística
  - Resiliência a falhas
  - Idempotência (não repetir operações desnecessárias)
  - Fallback progressivo automático
  - Override total por jogo

Ele atua como um "mini runtime de compatibilidade", abstraindo problemas comuns
de execução (dependências, registro, API gráfica, etc.).

-------------------------------------------------------------------------------

ENTRADA
-------
Uso:
  windows.launcher.sh <GAME_DIR> [EXECUTAVEL [ARGUMENTOS...]]

Parâmetros:
  GAME_DIR     Diretório raiz do jogo
  EXECUTAVEL   (Opcional) Caminho relativo ou absoluto do .exe

Se EXECUTAVEL não for fornecido:
  → O script consulta GAME_EXE ou tenta localizar um .exe.
  Os arquivos .pc deste projeto sempre informam o caminho relativo explícito.
  De $3 em diante, cada argumento é encaminhado separadamente ao jogo.
  Os mapas .sha256.json são lidos fora do Bash por scripts/windows_pc.py.
  Contrato e exemplo de invocação em _RCF/sistemas.md, seção Windows.

-------------------------------------------------------------------------------

ESTRUTURA DE DIRETÓRIOS
-----------------------
GAME_DIR/
  ├── *.exe
  ├── install*.reg       (opcional)
  ├── config.sh          (opcional)
  └── launch.log         (gerado)

PREFIX:
  /userdata/saves/windows/<GAME_NAME>/

Arquivos internos:
  .engine        → cache de engine detectada
  .deps.hash     → controle de dependências instaladas
  .state         → último status de execução
  .reg_*.hash    → controle de aplicação de registro

-------------------------------------------------------------------------------

FLUXO DE EXECUÇÃO
-----------------

1) Inicialização
   - Valida parâmetros
   - Resolve caminhos absolutos
   - Inicializa logging com rotação segura

2) Configuração local (opcional)
   - Se existir config.sh, ele é carregado
   - Permite override total de comportamento

3) Detecção de executável
   Prioridade:
     a) argumento fornecido
     b) variável GAME_EXE
     c) detecção automática via find

   Filtros:
     - ignora nomes iniciados por setup, install e unins

4) Detecção de engine (com cache)
   Heurísticas:
     Unity   → UnityPlayer.dll
     Unreal  → diretório Engine/
     DX9     → presença de d3d9.dll
     fallback → unknown

   Resultado é persistido em:
     PREFIX/.engine

5) Detecção de GPU
   Via lspci (se disponível):
     - intel
     - amd
     - nvidia

6) Aplicação de presets automáticos
   Apenas se não houver override manual:

     Unity/Unreal:
       Intel → vcrun2019 (sem DXVK)
       Outros → vcrun2019 + dxvk

     DX9:
       d3dx9 + vcrun2010

7) Inicialização do prefixo Wine
   - Cria se não existir
   - Valida integridade (system.reg)

8) Instalação de dependências (winetricks)
   - Baseado em hash do conjunto
   - Evita reinstalação redundante
   - Registro em:
       PREFIX/.deps.hash

9) Aplicação de registros (.reg)
   - Apenas arquivos install*.reg no root
   - Controle por hash individual
   - Evita reaplicação desnecessária

10) Execução com fallback progressivo

   Tentativa 1:
     execução normal

   Tentativa 2:
     desativa DXVK
     (WINEDLLOVERRIDES)

   Tentativa 3:
     renderização via software
     (LIBGL_ALWAYS_SOFTWARE=1)

   Se todas falharem:
     → erro definitivo

11) Persistência de estado
   PREFIX/.state:
     status=ok|fail

   Utilizado para diagnóstico e controle futuro

-------------------------------------------------------------------------------

VARIÁVEIS DE AMBIENTE IMPORTANTES
---------------------------------

Internas:
  WINEPREFIX
  WINEARCH
  PROTON_NO_ESYNC
  PROTON_NO_FSYNC

Condicionais:
  DXVK_ASYNC
  WINEDLLOVERRIDES
  LIBGL_ALWAYS_SOFTWARE

-------------------------------------------------------------------------------

CONFIGURAÇÃO POR JOGO (config.sh)
--------------------------------

Arquivo opcional localizado em GAME_DIR/config.sh

Exemplo:

  ENGINE="dx9"
  WINETRICKS_PACKAGES="d3dx9 vcrun2008"
  RUNNER="wine"
  PROTON_NO_ESYNC=0
  PROTON_NO_FSYNC=0

Prioridade máxima — sobrescreve comportamento automático.

-------------------------------------------------------------------------------

PROPRIEDADES DE ROBUSTEZ
------------------------

✔ Idempotência:
  - winetricks via hash
  - .reg via hash

✔ Fail-safe:
  - fallback gráfico automático
  - validação de prefixo
  - validação de executável

✔ Determinismo:
  - cache de engine
  - controle de estado

✔ Observabilidade:
  - logs detalhados por jogo

✔ Isolamento:
  - prefixo independente por jogo

-------------------------------------------------------------------------------

LIMITAÇÕES CONHECIDAS
---------------------

- Heurística de engine não cobre 100% dos casos
- Alguns jogos requerem ajustes manuais (winetricks adicionais)
- GPU Intel pode limitar DXVK
- Jogos muito antigos podem exigir overrides específicos

-------------------------------------------------------------------------------

EXTENSÕES FUTURAS (NÃO IMPLEMENTADAS)
-------------------------------------

- Banco de compatibilidade (tipo ProtonDB offline)
- Seleção automática Wine vs Proton GE
- Perfis por jogo conhecidos
- Diagnóstico estruturado automático

-------------------------------------------------------------------------------

CONCLUSÃO
---------

Este script transforma a execução de jogos Windows no Batocera em um processo:

  - previsível
  - resiliente
  - automatizado
  - controlável
  - offline

Sem depender de ferramentas externas complexas.

===============================================================================
SHELLDOC
set -Eeuo pipefail

# =========================
# INPUT
# =========================
if [ "$#" -lt 1 ]; then
  echo "Uso: $0 <GAME_DIR> [EXECUTAVEL [ARGUMENTOS...]]"
  exit 1
fi

VERIFICAR=0
if [[ "$1" == --verificar ]]; then
  [[ "$#" == 2 ]] || exit 2
  VERIFICAR=1
  shift
fi
GAME_DIR="$(cd -- "$1" && pwd -P)"
GAME_NAME="$(basename "$GAME_DIR")"

# Não tocar no executável, em configurações locais ou em saves desta pasta.
if [[ "$GAME_NAME" == "Phantom Breaker Battle Grounds Ultimate (BR)" ]]; then
  echo "Entrada suspensa para análise de segurança (81459)" >&2
  exit 3
fi

# Batocera 44 instala o Wine em /usr/wine e admite um runner por jogo.
# A seleção não cria o prefixo nem carrega scripts da pasta do jogo.
resolver_runner() {
  local versao="" home="" arq pc lib32 lib64
  local -a entradas=("$GAME_DIR"/*.pc)
  if [[ -n "${RUNNER:-}" ]]; then
    command -v "$RUNNER" >/dev/null 2>&1
    return
  fi
  if [[ -d /usr/wine ]]; then
    if [[ -x /usr/bin/batocera-settings-get ]]; then
      pc="$(basename "${entradas[0]}")"
      versao="$(/usr/bin/batocera-settings-get "windows[\"$pc\"].wine-runner" \
        windows.wine-runner global.wine-runner 2>/dev/null || true)"
      if [[ -z "$versao" || "$versao" == auto ]]; then
        versao="$(/usr/bin/batocera-settings-get "windows[\"$pc\"].core" \
          windows.core global.core 2>/dev/null || true)"
      fi
    fi
    case "$versao" in
      ""|auto|lutris|wine-tkg) home=/usr/wine/wine-tkg ;;
      proton|wine-proton) home=/usr/wine/wine-proton ;;
      *)
        [[ "$versao" != .* && "$versao" != */* ]] || return 1
        home="/userdata/system/wine/custom/$versao" ;;
    esac
    for arq in "$home/lib/wine/i386-unix/wine" "$home/bin/wine" \
               "$home/lib/wine/x86_64-unix/wine64" "$home/bin/wine64"; do
      if [[ -f "$arq" && -x "$arq" ]]; then
        RUNNER="$arq"
        break
      fi
    done
    [[ -n "${RUNNER:-}" ]] || return 1
    lib32="$home/lib/wine"
    lib64="$lib32"
    if [[ -d "$home/lib32/wine" ]]; then lib32="$home/lib32/wine"; fi
    if [[ -d "$home/lib64/wine" ]]; then lib64="$home/lib64/wine"; fi
    export PATH="$home/bin:$PATH"
    export LD_LIBRARY_PATH="/lib32:$lib32/i386-unix:/lib:/usr/lib:$lib64/x86_64-unix${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
    export WINEDLLPATH="$lib32/i386-windows:$lib64/x86_64-windows"
    export LIBGL_DRIVERS_PATH="/lib32/dri:/usr/lib/dri"
    if [[ -x "$home/bin/wineserver" ]]; then export WINESERVER="$home/bin/wineserver"; fi
    return 0
  fi
  RUNNER=wine
  command -v "$RUNNER" >/dev/null 2>&1
}

if (( VERIFICAR )); then
  resolver_runner || { echo "Wine indisponível" >&2; exit 1; }
  printf '%s\n' "$RUNNER"
  exit 0
fi

LOG="$GAME_DIR/launch.log"
PREFIX="/userdata/saves/windows/$GAME_NAME"

STATE_FILE="$PREFIX/.state"
ENGINE_FILE="$PREFIX/.engine"
DEPS_FILE="$PREFIX/.deps.hash"

# =========================
# LOG (fail-safe)
# =========================
# A existência do prefixo antes do wineboot não comprova inicialização.
mkdir -p "$PREFIX"
GAME_ARGS=("${@:3}")

if [ -f "$LOG" ]; then
  size=$(stat -c%s "$LOG" 2>/dev/null || echo 0)
  [ "$size" -gt 102400 ] && mv -f "$LOG" "$LOG.old" 2>/dev/null || true
fi

log() {
  echo "[$(date '+%F %T')] $*" >> "$LOG"
}

log "==== START $GAME_NAME ===="
if [[ "${RETRODATA_ORIGEM:-}" == es-windows-sh ]]; then
  log "[ROTA] EmulationStation -> batocera-launch -> sh -> .pc"
fi

# =========================
# CONFIG LOCAL (override)
# =========================
if [ "${RETRODATA_ALLOW_CONFIG:-0}" = 1 ] && [ -f "$GAME_DIR/config.sh" ]; then
  # shellcheck disable=SC1090
  source "$GAME_DIR/config.sh"
  log "[CFG] config.sh carregado"
fi

# =========================
# HASH TOOL
# =========================
if command -v md5sum >/dev/null 2>&1; then
  HASH_CMD="md5sum"
elif command -v sha1sum >/dev/null 2>&1; then
  HASH_CMD="sha1sum"
else
  HASH_CMD="cksum"
fi

# =========================
# RUNNER
# =========================
if ! resolver_runner; then
  log "[ERRO] runner de Wine indisponível"
  echo "Wine indisponível para $GAME_NAME" >&2
  exit 1
fi
log "[WINE] $RUNNER"

# =========================
# WINETRICKS BIN
# =========================
WINETRICKS_BIN="$(command -v winetricks || true)"
if [[ -z "$WINETRICKS_BIN" && -x /usr/wine/winetricks ]]; then
  WINETRICKS_BIN=/usr/wine/winetricks
fi

# =========================
# CACHE GLOBAL (OFFLINE-FIRST)
# =========================
CACHE_ROOT="/userdata/system/winecache"
WINETRICKS_CACHE="$CACHE_ROOT/winetricks"

mkdir -p "$WINETRICKS_CACHE" 2>/dev/null || true

export WINETRICKS_CACHE="$WINETRICKS_CACHE"
export WINETRICKS_NO_CLEANUP=1

log "[CACHE] $WINETRICKS_CACHE"

# =========================
# DETECÇÃO DE REDE (FAIL-SAFE)
# =========================
ONLINE=0

if [ "${RETRODATA_ALLOW_DEPS:-0}" = 1 ] && command -v ping >/dev/null 2>&1; then
  if ping -c1 -W1 8.8.8.8 >/dev/null 2>&1; then
    ONLINE=1
  fi
fi

log "[NET] online=$ONLINE"

# =========================
# EXECUTÁVEL
# =========================
resolve_exe() {
  local exe="$1"

  # Um nome relativo pertence ao jogo, mesmo que haja um homônimo no frontend.
  if [[ "$exe" == /* ]]; then
    [ -f "$exe" ] && { printf '%s\n' "$exe"; return; }
  elif [[ "/$exe/" != */../* && -f "$GAME_DIR/$exe" ]]; then
    printf '%s\n' "$GAME_DIR/$exe"
    return
  fi

  return 1
}

detect_exe() {
  find "$GAME_DIR" -type f -iname "*.exe" \
    ! -iname "unins*.exe" \
    ! -iname "setup*.exe" \
    ! -iname "install*.exe" \
    | sort | head -n 1
}

if [ "$#" -ge 2 ] && [ -n "$2" ]; then
  GAME_EXE="$(resolve_exe "$2")" || {
    log "[ERRO] executável inválido: $2"
    exit 1
  }
else
  GAME_EXE="${GAME_EXE:-}"
  [ -z "$GAME_EXE" ] && GAME_EXE="$(detect_exe || true)"

  [ -z "$GAME_EXE" ] && {
    log "[ERRO] nenhum executável encontrado"
    exit 1
  }
fi

[ ! -f "$GAME_EXE" ] && {
  log "[ERRO] exe inexistente"
  exit 1
}

EXE_DIR="$(dirname "$GAME_EXE")"
EXE_NAME="$(basename "$GAME_EXE")"

# =========================
# ENGINE DETECTION
# =========================
detect_engine() {
  [ -f "$GAME_DIR/UnityPlayer.dll" ] && { echo "unity"; return; }
  [ -d "$GAME_DIR/Engine" ] && { echo "unreal"; return; }
  find "$GAME_DIR" -iname "d3d9.dll" | grep -q . && { echo "dx9"; return; }
  echo "unknown"
}

ENGINE="${ENGINE:-}"

if [ -n "$ENGINE" ]; then
  log "[ENGINE] manual: $ENGINE"
elif [ -f "$ENGINE_FILE" ]; then
  ENGINE="$(cat "$ENGINE_FILE")"
  log "[ENGINE] cache: $ENGINE"
else
  ENGINE="$(detect_engine)"
  echo "$ENGINE" > "$ENGINE_FILE" 2>/dev/null || true
  log "[ENGINE] detectado: $ENGINE"
fi

# =========================
# GPU DETECTION
# =========================
GPU="unknown"
if command -v lspci >/dev/null 2>&1; then
  lspci | grep -qi intel && GPU="intel"
  lspci | grep -Eqi "amd|radeon" && GPU="amd"
  lspci | grep -qi nvidia && GPU="nvidia"
fi
log "[GPU] $GPU"

# =========================
# PRESETS
# =========================
if [ -z "${WINETRICKS_PACKAGES:-}" ]; then
  case "$ENGINE" in
    unity|unreal)
      if [ "$GPU" = "intel" ]; then
        WINETRICKS_PACKAGES="vcrun2019"
      else
        WINETRICKS_PACKAGES="vcrun2019 dxvk"
        export DXVK_ASYNC=1
      fi
      ;;
    dx9)
      WINETRICKS_PACKAGES="d3dx9 vcrun2010"
      ;;
  esac
fi

# =========================
# AMBIENTE
# =========================
export WINEPREFIX="$PREFIX"
export WINEARCH="${WINEARCH:-win64}"
export PROTON_NO_ESYNC="${PROTON_NO_ESYNC:-1}"
export PROTON_NO_FSYNC="${PROTON_NO_FSYNC:-1}"

# =========================
# PREFIXO
# =========================
if [ ! -f "$PREFIX/system.reg" ]; then
  log "[INIT] criando prefixo"
  mkdir -p "$PREFIX"
  "$RUNNER" wineboot -u >> "$LOG" 2>&1 || exit 1
fi

[ ! -f "$PREFIX/system.reg" ] && {
  log "[ERRO] prefixo inconsistente"
  exit 1
}

# =========================
# WINETRICKS (OFFLINE-FIRST + HASH)
# =========================
if [ "${RETRODATA_ALLOW_DEPS:-0}" = 1 ] && [ -n "${WINETRICKS_PACKAGES:-}" ] && [ -n "$WINETRICKS_BIN" ]; then

  hash_now="$(echo "$WINETRICKS_PACKAGES" | $HASH_CMD | awk '{print $1}')"
  hash_old="$(cat "$DEPS_FILE" 2>/dev/null || echo '')"

  if [ "$hash_now" != "$hash_old" ]; then

    log "[DEPS] instalando: $WINETRICKS_PACKAGES"

    success=0

    if [ "$ONLINE" -eq 1 ]; then
      log "[DEPS] modo online"
      if WINE="$RUNNER" "$WINETRICKS_BIN" -q $WINETRICKS_PACKAGES >> "$LOG" 2>&1; then
        success=1
      else
        log "[WARN] falha online, tentando offline"
      fi
    fi

    if [ "$success" -eq 0 ]; then
      log "[DEPS] modo offline (cache)"
      if WINETRICKS_DOWNLOADER="false" \
         WINE="$RUNNER" "$WINETRICKS_BIN" -q $WINETRICKS_PACKAGES >> "$LOG" 2>&1; then
        success=1
      else
        log "[WARN] falha offline (cache incompleto)"
      fi
    fi

    if [ "$success" -eq 1 ]; then
      echo "$hash_now" > "$DEPS_FILE"
      log "[DEPS] OK"
    else
      log "[DEPS] não aplicado (mantendo tentativa futura)"
    fi

  else
    log "[DEPS] já aplicado"
  fi
fi

# =========================
# REGISTRO
# =========================
mapfile -t REG_FILES < <(
  find "$GAME_DIR" -maxdepth 1 -type f -iname "install*.reg" | sort
)

for reg in "${REG_FILES[@]}"; do
  if [ "${RETRODATA_ALLOW_REG:-0}" != 1 ]; then log "[REG] importação desativada"; break; fi
  base="$(basename "$reg")"
  hash_file="$PREFIX/.reg_${base}.hash"

  cur_hash="$($HASH_CMD "$reg" | awk '{print $1}')"
  old_hash="$(cat "$hash_file" 2>/dev/null || echo '')"

  if [ "$cur_hash" != "$old_hash" ]; then
    log "[REG] aplicando $base"
    # Uma falha continua pendente para a próxima execução.
    if "$RUNNER" regedit "$reg" >> "$LOG" 2>&1; then
      echo "$cur_hash" > "$hash_file"
    else
      log "[ERRO] falha $base"
      exit 1
    fi
  else
    log "[REG] $base sem alteração"
  fi
done

# =========================
# STATE
# =========================
LAST_STATUS="$(grep status "$STATE_FILE" 2>/dev/null | cut -d= -f2 || echo unknown)"

save_state() {
  echo "status=$1" > "$STATE_FILE"
}

# =========================
# EXECUÇÃO + FALLBACK
# =========================
cd "$EXE_DIR" || exit 1

run_game() {
  "$RUNNER" "$EXE_NAME" "${GAME_ARGS[@]}" >> "$LOG" 2>&1
}

log "[RUN] tentativa 1"
if run_game; then save_state ok; exit 0; fi

log "[FAIL] tentativa 1"

export WINEDLLOVERRIDES="dxgi=d;d3d11=d"
unset DXVK_ASYNC

log "[RUN] fallback DXVK OFF"
if run_game; then save_state ok; exit 0; fi

log "[FAIL] tentativa 2"

export LIBGL_ALWAYS_SOFTWARE=1

log "[RUN] fallback software"
if run_game; then save_state ok; exit 0; fi

log "[ERRO] falha definitiva"
save_state fail
exit 1
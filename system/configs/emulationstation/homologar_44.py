# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia.
"""Diagnóstico offline do Batocera 44 sem abrir jogos."""

import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import uuid
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree as ET

LOG = 'system/logs/retrodata/diagnostico.json'
PACOTE = 'system/retrodata44.pyz'
OK, PEND, FALHA = 'OK', 'PENDENTE', 'FALHA'
CORES = {
    'nes': ('fceumm', 'nestopia', 'mesen'),
    'snes': ('snes9x', 'snes9x2010', 'bsnes', 'bsnes_hd'),
    'megadrive': ('genesisplusgx', 'picodrive'),
    'psx': ('swanstation', 'pcsx_rearmed', 'mednafen_psx_hw'),
    'n64': ('mupen64plus_next', 'parallel_n64'),
    'fbneo': ('fbneo', 'mame', 'mame078plus', 'imame4all', 'fbalpha'),
}
EXTERNOS = {
    'ps2': ('pcsx2-qt', 'pcsx2', 'pcsx2-avx2'),
    'psx': ('duckstation-qt', 'duckstation'),
    'n64': ('mupen64plus', 'simple64-gui'),
    'windows': ('wine', 'wine64'),
}
ASSINATURAS = {
    'vulkan': r'VK_ERROR|failed to initialize vulkan',
    'gl': r'failed.*opengl|egl_bad|libgl error',
    'shader': r'(error|fail).*shader|shader.*(error|fail)',
    'audio': r'alsa lib|failed.*(audio|pulse)|audio.*error',
    'arcade': r'romset is unknown|missing rom|wrong crc',
    'bios': (
        r'(missing|failed|not found).*bios'
        r'|bios.*(missing|not found)'
    ),
    'wine': r'wine:.*(failed|error|could not)|err:module:',
    'disco': r'read-only file system|no space left|i/o error',
    'acesso': r'permission denied',
    'processo': (
        r'segmentation fault|core dumped|' r'traceback \(most recent'
    ),
}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def comando(*args):
    """Sondas fixas do sistema com limite de tempo."""
    try:
        env = dict(
            os.environ,
            PATH='/usr/bin:/usr/sbin:/bin:/sbin',
            LC_ALL='C',
        )
        if args[0] == 'bash':
            env = {'PATH': env['PATH'], 'LC_ALL': 'C'}
        with tempfile.TemporaryFile() as saida:
            p = subprocess.run(
                args,
                stdin=subprocess.DEVNULL,
                stdout=saida,
                stderr=subprocess.DEVNULL,
                env=env,
                timeout=10,
            )
            if p.returncode == 0:
                if args[0] == 'bash':
                    return 'sintaxe'
                if args[0] == 'aplay' and '-d' in args:
                    return 'aberto'
                saida.seek(0)
                return (
                    saida.read(131072)
                    .decode(errors='replace')
                    .strip()
                )
    except (OSError, subprocess.SubprocessError):
        pass
    return ''


def seguro(p, limite=2**20):
    if (
        p.is_symlink()
        or not p.is_file()
        or p.resolve() != p
        or p.stat().st_size > limite
    ):
        raise ValueError('arquivo ausente ou inseguro')
    return p.read_bytes()


def numero(txt):
    m = re.search(r'\d+(?:\.\d+){0,3}', txt)
    return m[0] if m else ''


def caminho_relativo(p):
    return (
        p
        and not p.startswith(('/', '\\'))
        and '\\' not in p
        and not any(k in ('', '.', '..') for k in p.split('/'))
        and p.isprintable()
    )


def servico(digest):
    if not re.fullmatch('[a-f0-9]{64}', digest):
        raise ValueError('assinatura inválida')
    return f"""#!/bin/bash
# Retrodata44 - homologacao leve, sem aplicar alteracoes
case "$1" in
 start)
   (
     sleep 45
     cd /userdata/system || exit 1
     echo '{digest}  retrodata44.pyz' | sha256sum -c - || exit 1
     exec /usr/bin/python3 -I -B retrodata44.pyz --homologar --rapido
   ) </dev/null >/dev/null 2>&1 &
   ;;
 stop) exit 0 ;;
esac
""".encode()


class Auditoria:
    def __init__(self, tv, pacote, raiz, rapido=False, sonda=comando):
        self.tv = tv
        self.pacote = pacote
        self.raiz = raiz
        self.dados = raiz / 'userdata'
        self.rapido = rapido
        self.sonda = sonda
        self.itens = []
        self.mudancas = {}
        self.catalogos = set()
        self.verificado = False
        self.gravavel = False
        self.versoes = {}
        self.launcher = False
        self.hash = sha(seguro(pacote, 8 << 20))

    def item(self, codigo, estado, dados, acao=''):
        self.itens.append(
            dict(
                codigo=codigo,
                estado=estado,
                dados=dados,
                acao=acao if estado != OK else '',
            )
        )

    def testar(self, codigo, funcao, acao):
        try:
            funcao()
        except Exception as e:
            self.item(
                codigo,
                FALHA,
                dict(
                    erro=type(e).__name__,
                    errno=getattr(e, 'errno', None),
                ),
                acao,
            )

    def alvo(self):
        v = (
            seguro(
                self.raiz / 'usr/share/batocera/batocera.version',
                4096,
            )
            .decode()
            .strip()
        )
        arquitetura = platform.machine()
        self.verificado = bool(
            re.match(r'^44(?:\D|$)', v)
            and arquitetura == 'x86_64'
            and sys.platform == 'linux'
        )
        self.item(
            'batocera',
            OK if self.verificado else FALHA,
            dict(
                versao=numero(v),
                arquitetura=arquitetura,
                python=platform.python_version(),
                kernel=numero(platform.release()),
            ),
            'Usar Batocera 44 x86_64.',
        )

    def disco(self):
        fs, opcoes = '', ''
        try:
            linhas = (
                (self.raiz / 'proc/self/mountinfo')
                .read_text()
                .splitlines()
            )
        except OSError:
            linhas = []
        for linha in linhas:
            a, _, b = linha.partition(' - ')
            campos = a.split()
            if len(campos) > 5 and campos[4] == '/userdata' and b:
                fs, opcoes = b.split()[0], campos[5].split(',')
        if not fs:
            fs = self.sonda(
                'findmnt',
                '-n',
                '-o',
                'FSTYPE',
                '--mountpoint',
                '/userdata',
            )
            opcoes = self.sonda(
                'findmnt',
                '-n',
                '-o',
                'OPTIONS',
                '--mountpoint',
                '/userdata',
            ).split(',')
        livre = shutil.disk_usage(self.dados).free
        self.gravavel = False
        if (
            fs
            and 'rw' in opcoes
            and livre >= 64 << 20
            and self.dados.resolve() == self.dados
        ):
            with tempfile.TemporaryDirectory(dir=self.dados) as d:
                p = Path(d) / 'escrita'
                self.tv.gravar(p, None, b'retrodata')
                self.tv.gravar(p, b'retrodata', b'44')
                self.gravavel = (
                    p.read_bytes() == b'44' and 'noexec' not in opcoes
                )
        self.item(
            'armazenamento',
            FALHA
            if not self.gravavel or 'noexec' in opcoes
            else OK
            if fs == 'ext4'
            else PEND,
            dict(
                tipo=fs[:24],
                livre_mib=livre >> 20,
                gravacao=self.gravavel,
                executavel='noexec' not in opcoes if fs else None,
            ),
            (
                'Verificar montagem de /userdata, espaço e '
                'permissões. Nunca formatar pelo diagnóstico.'
            ),
        )

    def gpu(self):
        drm = self.raiz / 'sys/class/drm'
        placas = list(drm.glob('card[0-9]*/device/vendor'))
        ids = [p.read_text().strip() for p in placas if p.is_file()]
        ids = [i for i in ids if re.fullmatch(r'0x[0-9a-f]{4}', i)]
        render = any(
            os.access(n, os.R_OK | os.W_OK)
            for n in (self.raiz / 'dev/dri').glob('renderD*')
        )
        gl = self.sonda('glxinfo', '-B')
        vk = self.sonda('vulkaninfo', '--summary')
        info = gl + ' ' + vk
        software = bool(
            re.search('llvmpipe|softpipe|lavapipe|swrast', gl, re.I)
        )
        gpu = bool(
            re.search('OpenGL renderer string', gl, re.I)
            or re.search(r'(INTEGRATED|DISCRETE)_GPU', vk)
        )
        self.item(
            'gpu',
            FALHA if software else OK if gpu and render else PEND,
            dict(
                pci=ids[:8],
                render=render,
                opengl='OpenGL renderer' in gl,
                vulkan='deviceName' in vk,
                software_gl=software,
                intel='0x8086' in ids or 'intel' in info.lower(),
            ),
            (
                'Verificar driver, acesso a /dev/dri e '
                'sessão gráfica. Repetir com o menu ativo.'
            ),
        )

    def hdmi(self):
        conexoes = {}
        for p in sorted(
            (self.raiz / 'sys/class/drm').glob('card*-*/status')
        ):
            if p.read_text().strip() != 'connected':
                continue
            modos = p.with_name('modes')
            resolucoes = (
                modos.read_text().splitlines()
                if modos.exists()
                else []
            )
            conexoes[p.parent.name] = {
                '1080p': '1920x1080' in resolucoes,
                '4k': '3840x2160' in resolucoes,
                'ativa': p.with_name('enabled').exists()
                and p.with_name('enabled').read_text().strip()
                == 'enabled',
            }
        resolucao = self.sonda(
            'batocera-resolution', 'currentResolution'
        )
        hz = numero(self.sonda('batocera-resolution', 'refreshRate'))
        if not resolucao or not hz:
            xr = self.sonda('xrandr', '--current')
            m = re.search(
                r'(?m)^\s+(\d+x\d+)\s+.*?(\d+(?:\.\d+)?)\*', xr
            )
            if m:
                resolucao, hz = m.groups()
        r = re.search(r'\d+x\d+', resolucao)
        resolucao = r[0] if r else ''
        tela = any(
            'HDMI' in k and v['ativa'] and v['1080p']
            for k, v in conexoes.items()
        )
        self.item(
            'hdmi',
            OK
            if tela
            and resolucao == '1920x1080'
            and hz
            and float(hz) > 49
            else PEND,
            dict(conectores=conexoes, resolucao=resolucao, hz=hz),
            (
                'Conferir HDMI, 1080p e taxa após reiniciar o '
                'menu. Adaptadores podem aparecer como DP.'
            ),
        )

    def audio(self):
        sinks = self.sonda(
            'pactl', 'list', 'short', 'sinks'
        ).splitlines()
        padrao = self.sonda('pactl', 'get-default-sink')
        mudo = self.sonda('pactl', 'get-sink-mute', '@DEFAULT_SINK@')
        alternativo = (
            self.sonda('wpctl', 'status') if not sinks else ''
        )
        placas = self.sonda('aplay', '-l')
        sinal = False
        if not self.rapido:
            # Um segundo de zeros, sem mudar volume ou saída.
            sinal = (
                self.sonda(
                    'aplay',
                    '-d',
                    '1',
                    '-t',
                    'raw',
                    '-f',
                    'S16_LE',
                    '-c',
                    '2',
                    '-r',
                    '48000',
                    '/dev/zero',
                )
                == 'aberto'
            )
        self.item(
            'audio',
            OK
            if sinks
            and padrao
            and 'dummy' not in padrao
            and 'auto_null' not in padrao
            and 'no' in mudo
            and (self.rapido or sinal)
            else PEND,
            dict(
                saidas=len(sinks),
                hdmi_padrao='hdmi' in padrao.lower(),
                hdmi_disponivel='hdmi'
                in (placas + alternativo + str(sinks)).lower(),
                mudo='yes' in mudo if mudo else None,
                alsa='card ' in placas,
                fluxo_silencioso=None if self.rapido else sinal,
            ),
            (
                'Conferir saída HDMI, volume e som na TV. O fluxo '
                'silencioso testa abertura do dispositivo.'
            ),
        )

    def controles(self):
        pasta = self.raiz / 'dev/input'
        js = [
            p for p in pasta.glob('js[0-9]*') if os.access(p, os.R_OK)
        ]
        eventos = 0
        for p in list(pasta.glob('event[0-9]*'))[:32]:
            if not os.access(p, os.R_OK):
                continue
            props = self.sonda(
                'udevadm',
                'info',
                '--query=property',
                '--name=' + str(p),
            )
            eventos += int(
                'ID_INPUT_JOYSTICK=1' in props.splitlines()
            )
        sdl = self.sonda('sdl2-jstest', '--list')
        n = len(re.findall(r'(?im)^Joystick Name:', sdl))
        m = re.search(r'Found (\d+) joystick', sdl, re.I)
        if m:
            n = int(m[1])
        self.item(
            'controles',
            OK if n and (js or eventos) else PEND,
            dict(joysticks=len(js), evdev=eventos, sdl=n),
            (
                'Ligar os controles, conferir mapeamento no '
                'menu e repetir. Não há captura de teclado.'
            ),
        )

    def integridade(self):
        tv = self.tv
        with zipfile.ZipFile(self.pacote) as z:
            if (
                sorted(z.namelist()) != sorted(tv.MEMBROS)
                or z.testzip()
            ):
                raise ValueError('pacote divergente')
            for nome in tv.MEMBROS:
                if nome.endswith('.py'):
                    compile(z.read(nome), nome, 'exec')
                if nome.endswith('.json'):
                    json.loads(z.read(nome))
                if nome.endswith('.cfg'):
                    xml(z.read(nome))
            self.versoes = json.loads(z.read('versoes.json'))
            self.bases = json.loads(z.read('bios.json'))['sistemas']
            self.distribuidos = {
                n: z.read(
                    'homologar_windows.py'
                    if n == tv.WINDOWS[1]
                    else n
                )
                for n in tv.ARCADE + tv.WINDOWS
            }
        self.item(
            'pacote',
            OK,
            dict(
                membros=len(tv.MEMBROS),
                manutencao_no_windows=sum(
                    k.startswith(('scripts/', 'config/'))
                    or k.endswith('.ps1')
                    for k in self.versoes
                ),
            ),
        )

    def instalacao(self, sistema, arquivos):
        faltam = {}
        alterados = []
        for nome in arquivos:
            p = self.tv.arquivo(self.dados, nome)
            b = self.tv.ler(p)
            if b is None:
                faltam[nome] = (p, None, self.distribuidos[nome])
            elif b.replace(b'\r\n', b'\n') != self.distribuidos[
                nome
            ].replace(b'\r\n', b'\n'):
                alterados.append(nome)
        if not alterados and (sistema != 'windows' or self.launcher):
            self.mudancas.update(faltam)
        self.item(
            'integracao_' + sistema,
            FALHA if alterados or faltam else OK,
            dict(ausentes=list(faltam), divergentes=alterados),
            (
                'Restaurar ausentes com --corrigir. Conferir '
                'versões divergentes e launcher na entrega.'
            ),
        )

    def manifestos(self):
        faltam = []
        alterados = []
        total = 0
        self.launcher = False
        for nome, digest in sorted(self.versoes.items()):
            if (
                not nome.startswith(
                    ('system/', 'roms/windows/', 'shaders/')
                )
                or '[81459]' in nome
            ):
                continue
            if not caminho_relativo(nome):
                raise ValueError('manifesto inválido')
            total += 1
            p = self.dados / nome
            if not p.is_file():
                faltam.append(nome)
            elif sha(seguro(p, 8 << 20)) != digest:
                alterados.append(nome)
            elif (
                not self.rapido
                and nome.endswith(('.pc', '.sh'))
                and self.sonda(
                    'bash',
                    '--noprofile',
                    '--norc',
                    '-n',
                    '--',
                    str(p),
                )
                != 'sintaxe'
            ):
                alterados.append(nome)
            elif nome.endswith('/windows.launcher.sh'):
                self.launcher = True
        self.item(
            'entrega',
            PEND if faltam or alterados else OK,
            dict(
                total=total,
                ausentes=len(faltam),
                divergentes=len(alterados),
                exemplos=(faltam + alterados)[:12],
            ),
            'Comparar coleções, presets, scripts e sintaxe Bash.',
        )

    def video(self, leve):
        avisos = []
        filtros = []
        if self.raiz == Path('/'):
            _, avisos, filtros = self.tv.diagnostico(self.dados, leve)
        plano, alertas, ativos = self.tv.planejar(
            self.dados, self.raiz / 'boot', filtros
        )
        boot = plano.pop(self.tv.BOOT, None) is not None
        self.mudancas.update(plano)
        self.item(
            'perfil_tv',
            PEND if avisos or plano or alertas or boot else OK,
            dict(
                filtros=ativos,
                avisos=avisos,
                preferencias_a_rever=len(alertas),
                ajustes=list(plano),
                boot_pendente=boot,
            ),
            (
                'Revisar perfil e usar --corrigir para aplicar em '
                'SHARE. Conferir boot e exceções manualmente.'
            ),
        )

    def catalogo(self, s):
        pasta = self.dados / 'roms' / s
        jogos = xml(seguro(pasta / 'gamelist.xml', 32 << 20)).findall(
            'game'
        )
        vistas = set()
        problemas = []
        ignorados = 0
        for jogo in jogos:
            rel = jogo.findtext('path', '').removeprefix('./')
            if s == 'windows' and (
                jogo.get('id') == '81459' or '[81459]' in rel
            ):
                ignorados += 1
                continue
            p = pasta / rel
            if (
                not caminho_relativo(rel)
                or rel in vistas
                or p.resolve() != p
                or not (
                    p.is_file() or (s == 'windows' and p.is_dir())
                )
            ):
                problemas.append(identificador(rel))
            else:
                vistas.add(rel)
        self.catalogos.add(s)
        self.item(
            'catalogo_' + s,
            OK if vistas and not problemas else FALHA,
            dict(
                entradas=len(jogos),
                validas=len(vistas),
                suspensas=ignorados,
                problemas=len(problemas),
                ids=problemas[:30],
            ),
            (
                'Verificar gamelist.xml, duplicidades, '
                'extensão e maiúsculas no ext4.'
            ),
        )

    def bios(self, sistema):
        arquivos = self.bases[sistema]
        prontas = []
        divergentes = []
        for nome, hashes in arquivos.items():
            if not caminho_relativo(nome):
                raise ValueError('BIOS inválida')
            p = self.dados / nome
            if p.is_file():
                digest = hashlib.md5(
                    seguro(p, 32 << 20), usedforsecurity=False
                ).hexdigest()
                (prontas if digest in hashes else divergentes).append(
                    nome
                )
        self.item(
            'bios_' + sistema,
            OK if prontas and not divergentes else PEND,
            dict(
                reconhecidas=prontas,
                divergentes=divergentes,
                esperadas=list(arquivos),
            ),
            (
                'Verificar BIOS, região e conjunto. Uma '
                'variante válida não comprova todas as regiões.'
            ),
        )

    def emuladores(self, s):
        usr = self.raiz / 'usr'
        bins = [usr / 'bin' / n for n in EXTERNOS.get(s, ())]
        if s == 'windows':
            bins.extend((usr / 'wine').glob('*/bin/wine'))
            bins.extend((usr / 'wine').glob('*/bin/wine64'))
            bins.extend(
                [usr / 'wine/bin/wine', usr / 'wine/bin/wine64']
            )
        if s == 'ps2':
            bins.extend(usr.glob('pcsx2*/bin/pcsx2*'))
        externos = [
            p
            for p in bins
            if p.is_file()
            and os.access(p, os.X_OK)
            and p.resolve().is_relative_to(usr)
        ]
        cores = [
            n
            for n in CORES.get(s, ())
            if (usr / 'lib/libretro' / (n + '_libretro.so')).is_file()
            and (
                usr / 'share/libretro/info' / (n + '_libretro.info')
            ).is_file()
        ]
        retro = bool(cores and self.retroarch)
        ver = ''
        if s == 'windows':
            for p in externos:
                ver = numero(self.sonda(str(p), '--version'))
                if ver:
                    break
        estado = (
            OK
            if (ver if s == 'windows' else externos or retro)
            else PEND
        )
        self.item(
            'emulador_' + s,
            estado,
            dict(
                binarios=[p.name for p in externos][:10],
                nucleos=cores,
                wine=ver,
            ),
            (
                'Conferir binário ou núcleo '
                'disponível e seleção por jogo no menu.'
            ),
        )

    def arcade(self):
        import types

        nome = self.tv.ARCADE[0]
        modulo = types.ModuleType('retrodata_arcade')
        exec(
            compile(self.distribuidos[nome], nome, 'exec'),
            vars(modulo),
        )
        pasta = self.dados / 'roms/fbneo'
        jogos = xml(seguro(pasta / 'gamelist.xml', 32 << 20)).findall(
            'game'
        )
        contagem = Counter()
        falhas = []
        for jogo in jogos:
            rel = jogo.findtext('path', '').removeprefix('./')
            try:
                if (
                    not caminho_relativo(rel)
                    or (pasta / rel).resolve() != pasta / rel
                ):
                    raise ValueError('caminho inválido')
                with modulo.sessao(
                    self.raiz, pasta / rel, ['-system', 'fbneo']
                ) as cmd:
                    if '-core' not in cmd:
                        raise ValueError('rota indisponível')
                    contagem[cmd[-1]] += 1
            except Exception as e:
                falhas.append([identificador(rel), type(e).__name__])
        self.item(
            'arcade',
            FALHA if falhas or not jogos else OK,
            dict(
                rotas=dict(contagem),
                falhas=len(falhas),
                exemplos=falhas[:50],
            ),
            (
                'Conferir mapa instalado, arquivos '
                'de suporte, CRC e núcleos.'
            ),
        )

    def windows(self):
        from homologar_windows import homologar

        rel = homologar(self.raiz)

        def pendencias(itens):
            return [
                [i['codigo'], i['estado']]
                for i in itens
                if i['estado'] not in ('OK', 'NATIVO')
            ][:20]

        self.item(
            'windows',
            rel['resultado'],
            dict(
                sistema=pendencias(rel['sistema']),
                resumo=rel['resumo'],
                jogos=[
                    dict(
                        id=identificador('[' + str(j['id']) + ']'),
                        estado=j['estado'],
                        testes=pendencias(j['testes']),
                    )
                    for j in rel['jogos'][:100]
                ],
            ),
            (
                'Conferir ponte, .pc, JSON, Wine e '
                'prefixo por ID. Preservar bloqueios.'
            ),
        )

    def incidentes(self):
        p = self.tv.arquivo(
            self.dados, 'system/.retrodata-arcade.json'
        )
        if not p.exists():
            return
        eventos = []
        for e in json.loads(seguro(p))['eventos'][-30:]:
            core = e.get('nucleo')
            rc = e.get('retorno')
            eventos.append(
                dict(
                    id=identificador(e['arquivo']),
                    nucleo=core if core in CORES['fbneo'] else None,
                    retorno=rc if type(rc) is int else None,
                    avisos=len(e['avisos']),
                )
            )
        self.item(
            'historico_arcade',
            PEND if eventos else OK,
            eventos,
            (
                'Incidentes anteriores podem já estar '
                'resolvidos. Conferir por ID.'
            ),
        )

    def registros(self):
        sinais = {}
        for nome in ('es_launch_stderr.log', 'es_launch_stdout.log'):
            p = self.tv.arquivo(self.dados, 'system/logs/' + nome)
            if not p.is_file():
                continue
            with p.open('rb') as f:
                f.seek(max(0, p.stat().st_size - 131072))
                trecho = f.read(131072).decode(errors='replace')
            sinais[nome] = [
                k
                for k, r in ASSINATURAS.items()
                if re.search(r, trecho, re.I)
            ]
        self.item(
            'ultimo_lancamento',
            OK if sinais and not any(sinais.values()) else PEND,
            sinais,
            (
                'Repetir após reproduzir a falha. '
                'Indícios no log precisam de confirmação.'
            ),
        )

    def servico(self, instalar):
        p = self.tv.arquivo(self.dados, self.tv.SERVICO)
        antes = self.tv.ler(p)
        novo = servico(self.hash)
        if antes is None and not instalar:
            return
        if instalar and antes != novo:
            m = re.search(rb'[a-f0-9]{64}', antes or b'')
            if self.pacote != self.dados / PACOTE or (
                antes is not None
                and (not m or antes != servico(m[0].decode()))
            ):
                raise ValueError('serviço ou caminho não gerenciado')
            self.mudancas[self.tv.SERVICO] = (p, antes, novo)
        self.item(
            'servico',
            OK if antes == novo else PEND,
            dict(instalado=antes is not None),
            (
                'Atualizar serviço junto com o pacote '
                'e ativar no menu de serviços.'
            ),
        )

    def configuracoes(self, args):
        self.mudancas = {}
        self.testar(
            'entrega',
            self.manifestos,
            'Conferir permissões e arquivos em SHARE.',
        )
        self.testar(
            'perfil_tv',
            lambda: self.video(args.leve),
            'Revisar batocera.conf e permissões.',
        )
        for s, nomes in [
            ('windows', self.tv.WINDOWS),
            ('fbneo', self.tv.ARCADE),
        ]:
            if s in self.catalogos:
                self.testar(
                    'integracao_' + s,
                    lambda: self.instalacao(s, nomes),
                    'Verificar arquivos de integração.',
                )
        self.testar(
            'servico',
            lambda: self.servico(args.instalar_servico),
            'Preservar o serviço local e revisar pacote.',
        )

    def exigir_ocioso(self):
        if (
            not self.verificado
            or not self.gravavel
            or not self.integro
            or self.rapido
        ):
            raise ValueError('pré-requisitos ausentes')
        for p in (self.raiz / 'proc').glob('[0-9]*/comm'):
            try:
                if re.match(
                    r'batocera-launch|emulatorlaunch|retroarch|pcsx2|'
                    r'wine|duckstation|mupen64',
                    p.read_text(),
                    re.I,
                ):
                    raise RuntimeError('em uso')
            except FileNotFoundError:
                continue

    def corrigir(self, args):
        self.exigir_ocioso()
        alvos = list(self.mudancas)
        self.reserva = self.tv.aplicar(self.dados, self.mudancas)
        if self.reserva:
            print('Reserva', self.reserva, file=sys.stderr)
            del self.itens[self.inicio :]
            self.configuracoes(args)
        restantes = [n for n in alvos if n in self.mudancas]
        self.item(
            'correcao',
            FALHA if restantes else OK,
            dict(aplicados=alvos, restantes=restantes),
            'Conferir nova medição antes de restaurar.',
        )

    def rodar(self, args):
        self.reserva = None
        for nome, teste, acao in [
            (
                'armazenamento',
                self.disco,
                'Verificar /userdata e permissões.',
            ),
            ('gpu', self.gpu, 'Verificar drivers gráficos.'),
            ('hdmi', self.hdmi, 'Verificar tela ativa.'),
            ('audio', self.audio, 'Conferir saída de áudio.'),
            (
                'controles',
                self.controles,
                'Verificar controles e drivers.',
            ),
            (
                'ultimo_lancamento',
                self.registros,
                'Conferir permissões dos logs.',
            ),
            (
                'pacote',
                self.integridade,
                'Gerar novamente o pacote no Windows.',
            ),
        ]:
            self.testar(nome, teste, acao)
        self.integro = self.itens[-1]['estado'] == OK
        self.retroarch = numero(self.sonda('retroarch', '--version'))
        launch = self.raiz / 'usr/bin/batocera-launch'
        self.item(
            'frontend',
            OK
            if self.retroarch
            and launch.is_file()
            and os.access(launch, os.X_OK)
            else PEND,
            dict(retroarch=self.retroarch, launcher=launch.is_file()),
            'Verificar RetroArch e batocera-launch.',
        )
        for s in sorted(set(CORES) | set(EXTERNOS)):
            if self.rapido:
                if (
                    self.dados / 'roms' / s / 'gamelist.xml'
                ).is_file():
                    self.catalogos.add(s)
            else:
                self.testar(
                    'catalogo_' + s,
                    lambda: self.catalogo(s),
                    'Rever gamelist.xml e diretórios na entrega.',
                )
            self.testar(
                'emulador_' + s,
                lambda: self.emuladores(s),
                'Verificar emulador.',
            )
        self.testar(
            'historico_arcade',
            self.incidentes,
            'Rever histórico local.',
        )
        self.inicio = len(self.itens)
        self.configuracoes(args)
        if args.corrigir:
            self.testar(
                'correcao',
                lambda: self.corrigir(args),
                (
                    'Fechar jogos e Wine, conferir '
                    'armazenamento e versões.'
                ),
            )
        if not self.rapido:
            for s in ('ps2', 'psx', 'neogeo'):
                self.testar(
                    'bios_' + s,
                    lambda: self.bios(s),
                    'Verificar BIOS local.',
                )
            self.testar(
                'windows', self.windows, 'Rever integração Windows.'
            )
            if self.gravavel and any(
                i['codigo'] == 'integracao_fbneo'
                and i['estado'] == OK
                for i in self.itens
            ):
                self.testar(
                    'arcade',
                    self.arcade,
                    'Verificar mapa e arquivos arcade.',
                )
            else:
                self.item(
                    'arcade',
                    PEND,
                    {},
                    (
                        'Conferir espaço e integração '
                        'FBNeo antes de simular.'
                    ),
                )
        self.item(
            'teste_fisico',
            PEND,
            {},
            (
                'Confirmar enquadramento, fluidez, áudio, '
                'botões, saves e retorno ao menu em cada TV.'
            ),
        )
        return dict(
            id=uuid.uuid4().hex,
            utc=datetime.now(timezone.utc).isoformat(
                timespec='seconds'
            ),
            pacote=self.hash,
            rapido=self.rapido,
            reserva=self.reserva,
            resumo=dict(Counter(i['estado'] for i in self.itens)),
            itens=self.itens,
        )


def identificador(nome):
    m = re.search(r'\[(\d{1,12})\]', nome)
    return m[1] if m else sha(nome.encode())[:12]


def xml(b):
    texto = b.decode('utf-8-sig')
    if '<!DOCTYPE' in texto.upper():
        raise ValueError('DTD')
    return ET.fromstring(texto)


def serializar(doc):
    return (
        json.dumps(doc, ensure_ascii=False, indent=2) + '\n'
    ).encode()


def anterior(b):
    if b is None:
        return {}, []
    doc = json.loads(b)
    if doc['esquema'] != 1 or doc['origem'] != 'retrodata44':
        raise ValueError('log desconhecido')
    atual = doc['ultima']
    completa = doc['completa'] if atual['rapido'] else atual
    hist = doc['historico'][-9:] + [
        {
            k: atual[k]
            for k in ('id', 'utc', 'rapido', 'reserva', 'resumo')
        }
    ]
    if (
        len(serializar(completa)) > 440000
        or len(serializar(hist)) > 16000
    ):
        raise ValueError('limite')
    return completa, hist


def executar(tv, pacote, args, raiz=Path('/')):
    a = Auditoria(tv, pacote, raiz, args.rapido)
    a.testar('batocera', a.alvo, 'Verificar versão.')
    if (
        not a.verificado
        or a.dados.resolve() != a.dados
        or not a.dados.is_dir()
    ):
        print(
            'Requer Batocera 44 x86_64 com /userdata local.',
            file=sys.stderr,
        )
        return 2
    import fcntl

    fd = os.open(a.dados, os.O_RDONLY | os.O_DIRECTORY)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            print(
                'Homologação ocupada ou bloqueio indisponível.',
                file=sys.stderr,
            )
            return 2
        try:
            p = tv.arquivo(a.dados, LOG)
            b = tv.ler(p)
            completa, hist = anterior(b)
        except (
            ValueError,
            OSError,
            KeyError,
            TypeError,
            RecursionError,
        ):
            print(
                (
                    'Destino de log inseguro ou inválido. '
                    'Preservado. Use outra cópia para análise.'
                ),
                file=sys.stderr,
            )
            return 2
        atual = a.rodar(args)
        doc = dict(
            esquema=1,
            origem='retrodata44',
            ultima=atual,
            completa=completa if args.rapido else None,
            historico=hist,
        )
        bruto = serializar(doc)
        try:
            if len(serializar(atual)) > 440000 or len(bruto) > 2**20:
                raise ValueError('limite')
            tv.gravar(p, b, bruto)
            if b is None:
                p.chmod(0o644)
        except (ValueError, OSError):
            print(
                'SHARE indisponível. Salve o JSON da saída.',
                file=sys.stderr,
            )
            print(bruto.decode())
            return 2
        print(p, atual['resumo'])
        for i in atual['itens']:
            if i['estado'] != OK:
                print(i['estado'], i['codigo'], i['acao'])
        return (
            1
            if FALHA in atual['resumo']
            else 3
            if PEND in atual['resumo']
            else 0
        )
    finally:
        os.close(fd)

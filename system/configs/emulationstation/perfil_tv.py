# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia.
"""Perfil de TV do Batocera 44. Sem argumentos só inspeciona."""

import argparse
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
from pathlib import Path

LIMITE = 'max-1920x1080'
CONF = 'system/batocera.conf'
BOOT = 'batocera-boot.conf'
FILTROS = {
    'xbrz': ('edge-smoothing/xbrz/2xbrz-linear', 'glcore'),
    'anime': ('sharpen/Anime4k', 'glcore'),
    'glsl': ('shaders_slang/xbrz/xbrz-freescale', 'gl'),
}
ILUSTRADOS = {
    'snes': (
        'The Lion King.Smc [2189].smc.7z',
        'The Magical Quest Starring Mickey Mouse.Smc [2237].smc.7z',
    ),
    'megadrive': (
        'World Of Illusion Starring Mickey Mouse '
        'And Donald.Md [46].md.7z',
        "Tiny Toon Adventures - Buster's Hidden "
        'Treasure.Md [79].md.7z',
    ),
}
SISTEMAS = (
    'nes snes megadrive fbneo mame neogeo psx n64 ps2 windows steam'
).split()
ANTIGAS = {
    'global.retroarch.video_driver',
    'global.retroarch.video_shader_enable',
}
MARCA = '# retrodata 44'
RESERVAS = 'system/.retrodata-tv'


ES = 'system/configs/emulationstation/'
ARCADE = [
    ES + n
    for n in (
        'retrodata_arcade.py',
        'arcade-44.json',
        'es_systems_retrodata_arcade.cfg',
    )
]


PACOTE = 'system/retrodata44.pyz'
SERVICO = 'system/services/Retrodata44'
WINDOWS = [
    ES + 'retrodata_windows.py',
    ES + 'homologar_windows.py',
    ES + 'es_systems_retrodata.cfg',
]
EXTRAS = {
    'homologar_44.py': ES + 'homologar_44.py',
    'homologar_windows.py': WINDOWS[1],
    WINDOWS[0]: WINDOWS[0],
    WINDOWS[2]: WINDOWS[2],
    'bios.json': 'config/bios-44.json',
}
MEMBROS = ['__main__.py', *ARCADE, *EXTRAS, 'versoes.json']


def integrar(dados, pacote, plano):
    """Instala a sobreposição por último, sem extrair nomes do ZIP."""
    import zipfile

    with zipfile.ZipFile(pacote) as z:
        exigir(
            sorted(z.namelist()) == sorted(MEMBROS),
            'pacote divergente',
        )
        for nome in ARCADE:
            p = arquivo(dados, nome)
            exigir(
                z.getinfo(nome).file_size <= 2**20, 'arquivo grande'
            )
            novo = z.read(nome)
            antes = ler(p)
            if antes != novo:
                plano[nome] = (p, antes, novo)


def exigir(ok, motivo):
    """Interrompe antes de sobrescrever estado não verificável."""
    if not ok:
        raise ValueError(motivo)


def preset(tipo):
    """Entrega apenas seleção YAML. Os passes vêm do Batocera."""
    return (
        f'{MARCA} · JeanCarloEM · '
        'https://github.com/jcempro/retrodata · RCF.md\n'
        '# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia.\n'
        f'default:\n  shader: {FILTROS[tipo][0]}\n'
    ).encode()


def destino(tipo):
    """Caminho relativo à partição de dados."""
    return f'shaders/configs/retrodata-{tipo}/rendering-defaults.yml'


def disponivel(tipo, dados, sistema):
    """Exige preset e todos os passes dentro da árvore de shaders."""
    nome, motor = FILTROS[tipo]
    ext = 'glslp' if motor == 'gl' else 'slangp'
    for base in (dados / 'shaders', sistema):
        arq = base / f'{nome}.{ext}'
        if not arq.exists():
            continue
        try:
            if not arq.resolve().is_relative_to(base.resolve()):
                return False
            texto = arq.read_text(encoding='utf-8-sig')
            campos = dict(
                re.findall(
                    r'(?m)^\s*(shaders?\d*)\s*=\s*"?([^"\s]+)', texto
                )
            )
            total = int(campos['shaders'])
            if not 1 <= total <= 8:
                return False
            for i in range(total):
                etapa = (arq.parent / campos[f'shader{i}']).resolve()
                if (
                    not etapa.is_relative_to(base.resolve())
                    or not etapa.is_file()
                    or not etapa.stat().st_size
                ):
                    return False
            return True
        except (ValueError, KeyError, OSError):
            return False
    return False


def opcoes(filtros, modo=LIMITE):
    """Separa modo HDMI, proporção, render interno e filtros 2D."""
    conf = {
        'es.resolution': LIMITE,
        'global.videomode': modo,
        'global.bezel': 'none',
        'global.ratio': 'core',
        'global.integerscale': '0',
        'global.smooth': '0',
        'global.shaderset': 'none',
        'global.vsync': '1',
        'global.retroarch.video_fullscreen': 'true',
        'global.retroarch.video_force_aspect': 'true',
        'ps2.emulator': 'pcsx2',
        'ps2.pcsx2_resolution': '1',
        'ps2.pcsx2_ratio': 'Auto 4:3/3:2',
        'ps2.pcsx2_scaling': 'false',
        'ps2.pcsx2_gfxbackend': '-1',
        'ps2.pcsx2_fxaa': 'false',
        'ps2.pcsx2_texture_loading': '1',
        'ps2.pcsx2_EnableWideScreenPatches': 'false',
    }
    for sistema in SISTEMAS:
        conf[sistema + '.bezel'] = 'none'
        conf[sistema + '.videomode'] = modo
        if sistema not in {'ps2', 'windows', 'steam'}:
            conf[sistema + '.ratio'] = 'core'
            conf[sistema + '.integerscale'] = '0'
    base = next((x for x in ('xbrz', 'glsl') if x in filtros), None)
    for sistema in ('nes', 'snes', 'megadrive'):
        escolhas = {sistema: base}
        for jogo in ILUSTRADOS.get(sistema, ()):
            escolhas[f'{sistema}["{jogo}"]'] = (
                'anime' if 'anime' in filtros else base
            )
        for secao, tipo in escolhas.items():
            conf[secao + '.shaderset'] = (
                'retrodata-' + tipo if tipo else 'none'
            )
            conf[secao + '.gfxbackend'] = (
                FILTROS[tipo][1] if tipo else None
            )
    return conf


def mesclar(bruto, ajustes, remover=()):
    """Concilia chaves exatas, mantendo comentários, EOL e BOM."""
    texto = bruto.decode('utf-8-sig')
    eol = '\r\n' if '\r\n' in texto else '\n'
    pendentes = dict(ajustes)
    saida = []
    for linha in texto.splitlines(keepends=True):
        chave, sep, _ = linha.partition('=')
        chave = chave.strip()
        if not sep or chave not in ajustes and chave not in remover:
            saida.append(linha)
        elif chave in pendentes:
            valor = pendentes.pop(chave)
            if valor is not None:
                saida.append(f'{chave}={valor}' + eol)
    novo = ''.join(saida)
    extras = [
        f'{k}={v}' for k, v in pendentes.items() if v is not None
    ]
    if extras:
        if novo and not novo.endswith('\n'):
            novo += eol
        if MARCA not in novo:
            novo += MARCA + eol
        novo += eol.join(extras) + eol
    return novo.encode(
        'utf-8-sig' if bruto.startswith(b'\xef\xbb\xbf') else 'utf8'
    )


def arquivo(base, rel):
    """Veda links, caminhos externos e arquivos compartilhados."""
    p = base / rel
    exigir(p.is_relative_to(base) and p.resolve() == p, p)
    if p.exists():
        exigir(p.is_file() and p.stat().st_nlink == 1, p)
    return p


def ler(p):
    """Distingue ausência de arquivo vazio e limita o tamanho."""
    if not p.exists():
        return None
    exigir(p.stat().st_size <= 2**20, p)
    return p.read_bytes()


def gravar(p, antes, depois):
    """Troca no mesmo volume após verificar integridade."""
    arquivo(p.parent, p.name)
    exigir(ler(p) == antes, 'edição concorrente: ' + p.name)
    if depois is None:
        p.unlink()
        return
    p.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=p.parent, delete=False) as f:
        tmp = Path(f.name)
    try:
        with tmp.open('wb') as f:
            f.write(depois)
            f.flush()
            os.fsync(f.fileno())
        if antes is not None:
            shutil.copymode(p, tmp)
        exigir(
            ler(tmp) == depois and ler(p) == antes,
            'falha de verificação',
        )
        os.replace(tmp, p)
    finally:
        tmp.unlink(missing_ok=True)


def assinatura(valor):
    """Identifica cada versão para reversão sem perder edições."""
    return (
        hashlib.sha256(valor).hexdigest()
        if valor is not None
        else None
    )


def aplicar(dados, mudancas):
    """Guarda reserva privada e desfaz falha parcial."""
    if not mudancas:
        return None
    identificador = uuid.uuid4().hex
    pasta = dados / RESERVAS / identificador
    exigir(pasta.resolve() == pasta, pasta)
    pasta.mkdir(mode=0o700, parents=True)
    manifesto = {}
    for i, (nome, (_, antes, depois)) in enumerate(mudancas.items()):
        if antes is not None:
            gravar(pasta / str(i), None, antes)
        manifesto[nome] = [i, assinatura(antes), assinatura(depois)]
    gravar(pasta / 'mapa.json', None, json.dumps(manifesto).encode())
    feitos = []
    try:
        for p, antes, depois in mudancas.values():
            gravar(p, antes, depois)
            feitos.append((p, antes, depois))
            exigir(ler(p) == depois, p)
    except BaseException:
        print('Reserva:', identificador, file=sys.stderr)
        for p, antes, depois in reversed(feitos):
            try:
                gravar(p, depois, antes)
            except (OSError, ValueError) as e:
                print('Reversão pendente:', e, file=sys.stderr)
        raise
    return identificador


def restaurar(dados, boot, identificador):
    """Restaura destinos conhecidos se o hash confere."""
    exigir(
        re.fullmatch('[a-f0-9]{32}', identificador),
        'reserva inválida',
    )
    raiz = f'{RESERVAS}/{identificador}/'
    m = json.loads(arquivo(dados, raiz + 'mapa.json').read_bytes())
    mudancas = {}
    for nome, (i, anterior, novo) in m.items():
        exigir(
            nome
            in {
                CONF,
                BOOT,
                SERVICO,
                PACOTE,
                *WINDOWS,
                *ARCADE,
                *(destino(t) for t in FILTROS),
            }
            and type(i) is int
            and 0 <= i < 6 + len(ARCADE) + len(WINDOWS),
            'mapa inválido',
        )
        p = arquivo(boot if nome == BOOT else dados, nome)
        atual = ler(p)
        if assinatura(atual) == anterior:
            continue
        origem = (
            ler(arquivo(dados, raiz + str(i))) if anterior else None
        )
        exigir(
            assinatura(origem) == anterior
            and assinatura(atual) == novo,
            'reserva inválida ou edição posterior: ' + nome,
        )
        mudancas[nome] = (p, atual, origem)
    return aplicar(dados, mudancas)


def conciliar(op, chave, modo):
    """Neutraliza geometria fixa por jogo/pasta só no escopo.
    O usuário pode restaurar cada preferência pelo backup da sessão.
    """
    m = re.fullmatch(
        r'(\w+)(?:[\x2e]folder)?(?:\[".*"\])?\.(.*)', chave
    )
    if not m or m[1] not in ['global', *SISTEMAS]:
        return False
    sistema, campo = m.groups()
    ajustes = {
        'videomode': modo,
        'bezel': 'none',
        'integerscale': '0',
        'retroarch.video_fullscreen': 'true',
        'retroarch.video_scale_integer': 'false',
        'retroarch.video_force_aspect': 'true',
    }
    if sistema not in {'windows', 'steam', 'ps2'}:
        ajustes['ratio'] = 'core'
    if sistema == 'ps2':
        for k in ('pcsx2_ratio', 'pcsx2_scaling', 'pcsx2_resolution'):
            ajustes[k] = op['ps2.' + k]
    if campo in ajustes:
        op[chave] = ajustes[campo]
        return True
    if re.fullmatch(
        r'retroarch\.(custom_viewport_(x|y|width|height)'
        r'|video_fullscreen_[xy]|aspect_ratio_index)',
        campo,
    ):
        op[chave] = None
        return True
    return False


def planejar(dados, boot, filtros, modo=LIMITE):
    """Instala YAML antes do perfil e isola boot somente leitura."""
    mudancas = {}
    alertas = []
    ativos = []
    for t in filtros:
        nome = destino(t)
        p = arquivo(dados, nome)
        antigo = ler(p)
        novo = preset(t)
        if antigo not in (None, novo):
            alertas.append('preset personalizado preservado: ' + nome)
            continue
        ativos.append(t)
        if antigo is None:
            mudancas[nome] = (p, None, novo)
    p = arquivo(dados, CONF)
    atual = ler(p)
    exigir(atual is not None, 'batocera.conf ausente')
    op = opcoes(ativos, modo)
    for linha in atual.decode('utf-8-sig').splitlines():
        k, sep, _ = linha.partition('=')
        k = k.strip()
        if (
            sep
            and not k.startswith(('#', ';'))
            and k not in op
            and k not in ANTIGAS
            and not conciliar(op, k, modo)
            and re.search(
                r'\.(videomode|bezel|ratio|integerscale|pcsx2_.*|shaderset|gfxbackend|retroarch\.video_(?:driver|shader_enable|fullscreen.*|scale_integer|force_aspect)|retroarch\.custom_viewport_.*)$',
                k,
            )
        ):
            alertas.append('rever preferência local: ' + k)
    novo = mesclar(atual, op, ANTIGAS)
    if novo != atual:
        mudancas[CONF] = (p, atual, novo)
    p = arquivo(boot, BOOT)
    antes = ler(p)
    if antes is None:
        alertas.append('boot ausente')
    else:
        depois = mesclar(antes, {'es.resolution': LIMITE})
        if antes != depois:
            if os.access(p, os.W_OK) and os.access(boot, os.W_OK):
                mudancas[BOOT] = (p, antes, depois)
            else:
                alertas.append(
                    'boot somente leitura, ajustar es.resolution='
                    + LIMITE
                )
    return mudancas, alertas, ativos


def consultar(chave):
    """Consulta somente operações de leitura com tempo limitado."""
    try:
        return subprocess.run(
            ['batocera-resolution', chave],
            timeout=8,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ''


def diagnostico(dados, leve):
    """Detecta saídas, Intel, RAM e evidência de falha de shader."""
    alertas = []
    modo = consultar('currentResolution')
    hz = consultar('refreshRate')
    lista = consultar('listModes')
    if not re.search(r'(?m)^1920x1080(?:[.: ]|$)', lista):
        alertas.append('1080p não confirmado na lista HDMI')
    if modo != '1920x1080':
        alertas.append('rever resolução após reiniciar o menu')
    mem = re.search(
        r'MemTotal:\s*(\d+)', Path('/proc/meminfo').read_text()
    )
    intel = any(
        p.read_text().strip() == '0x8086'
        for p in Path('/sys/class/drm').glob(
            'card[0-9]*/device/vendor'
        )
    )
    if not intel or not mem or int(mem[1]) < 6 * 1024**2:
        alertas.append('perfil Intel com 8 GB não confirmado')
        leve = True
    log = dados / 'system/logs/es_launch_stderr.log'
    if log.is_file() and log.resolve() == log:
        with log.open('rb') as f:
            f.seek(max(0, log.stat().st_size - 131072))
            erros = f.read().decode(errors='replace')
        if re.search(
            r'(?im)(fail|error).*shader|shader.*(fail|error)', erros
        ):
            alertas.append('falha de shader no último log, modo leve')
            leve = True
    sistema = Path('/usr/share/batocera/shaders')
    filtros = (
        []
        if leve
        else [t for t in FILTROS if disponivel(t, dados, sistema)]
    )
    if 'xbrz' in filtros and 'glsl' in filtros:
        filtros.remove('glsl')
    if not leve and not {'xbrz', 'anime'}.issubset(filtros):
        alertas.append(
            'passes ausentes, recuo para GLSL ou sem filtro'
        )
    return (
        {'resolucao': modo, 'hz': hz, 'intel': intel},
        alertas,
        filtros,
    )


def main():
    """Exige ação explícita para aplicar ou restaurar no aparelho."""
    cli = argparse.ArgumentParser(description=__doc__)
    acao = cli.add_mutually_exclusive_group()
    acao.add_argument('--aplicar', action='store_true')
    acao.add_argument('--restaurar', metavar='ID')
    cli.add_argument(
        '--leve', action='store_true', help='sem filtros'
    )
    acao.add_argument('--homologar', action='store_true')
    cli.add_argument('--corrigir', action='store_true')
    cli.add_argument('--rapido', action='store_true')
    cli.add_argument('--instalar-servico', action='store_true')
    args = cli.parse_args()
    if (
        args.corrigir or args.rapido or args.instalar_servico
    ) and not args.homologar:
        cli.error('use --homologar')
    if args.instalar_servico and not args.corrigir:
        cli.error('o serviço exige --corrigir')
    if args.rapido and args.corrigir:
        cli.error('modo rápido é somente diagnóstico')
    if args.homologar:
        if not sys.argv[0].endswith('.pyz'):
            cli.error('use retrodata44.pyz --homologar')
        from homologar_44 import executar

        return executar(
            sys.modules[__name__], Path(sys.argv[0]).resolve(), args
        )
    dados, boot = Path('/userdata'), Path('/boot')
    if args.restaurar:
        print(
            json.dumps(
                {'reserva': restaurar(dados, boot, args.restaurar)}
            )
        )
        return 0
    v = (
        Path('/usr/share/batocera/batocera.version')
        .read_text()
        .strip()
    )
    exigir(
        re.match(r'^44(?:\D|$)', v)
        and platform.machine() == 'x86_64',
        'requer Batocera 44 x86_64',
    )
    info, alertas, filtros = diagnostico(dados, args.leve)
    plano, avisos, ativos = planejar(dados, boot, filtros)
    if sys.argv[0].endswith('.pyz'):
        integrar(dados, Path(sys.argv[0]), plano)
    info.update(
        filtros=ativos,
        alertas=alertas + avisos,
        alteracoes=list(plano),
        simulacao=not args.aplicar,
    )
    if args.aplicar:
        try:
            info['reserva'] = aplicar(dados, plano)
        except PermissionError:
            if BOOT not in plano:
                raise
            plano.pop(BOOT)
            info['alertas'].append(
                'boot protegido, aplicado só userdata'
            )
            info['alteracoes'] = list(plano)
            info['reserva'] = aplicar(dados, plano)
    print(json.dumps(info, ensure_ascii=False, indent=2))
    return 3 if info['alertas'] or plano and not args.aplicar else 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, TypeError, AttributeError) as erro:
        print('Perfil TV:', erro, file=sys.stderr)
        sys.exit(1)

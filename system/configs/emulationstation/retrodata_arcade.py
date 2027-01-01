# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia.
"""Associação por conteúdo com nome curto no Batocera 44."""

import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from contextlib import ExitStack, contextmanager
from pathlib import Path

CORES = {'fbneo', 'mame078plus', 'imame4all'}
ES = 'userdata/system/configs/emulationstation'


# CRC, SHA-1 e nomes do DAT MAME 2003 Plus e 0.37b5.
LEGADO = {
    '9036d879': (
        '4f5ed7105b7128794654ce82b51723e16e389543',
        'sp-s2.sp1',
        'neo-geo.rom',
    ),
    '354029fc': (
        '4ae4bf23b4c2acff875775d4cbff5583893ce2a1',
        'sfix.sfx',
        'ng-sfix.rom',
    ),
    '97cf998b': (
        '977387a7c76ef9b21d0b01fa69830e949a9a9626',
        'mame.sm1',
        'ng-sm1.rom',
    ),
    'e09e253c': (
        '2b1c719531dac9bb503f22644e6e4236b91e7cfc',
        'mamelo.lo',
        None,
    ),
}


def componentes(p):
    """Lê apenas chips legados identificados, sem extrair caminhos."""
    membros = {}
    with zipfile.ZipFile(p) as z:
        for item in z.infolist():
            crc = f'{item.CRC:08x}'
            if crc in LEGADO and item.file_size in (65536, 131072):
                bruto = z.read(item)
                if (
                    hashlib.sha1(
                        bruto, usedforsecurity=False
                    ).hexdigest()
                    == LEGADO[crc][0]
                ):
                    membros[crc] = bruto
    return membros


def auxiliar(pasta, nome, esperado):
    """Valida o arquivo local usado como pai ou fonte de BIOS."""
    if not isinstance(nome, str) or Path(nome).name != nome:
        raise ValueError('fonte inválida')
    p = pasta / nome
    if not local(pasta, p) or sha(p) != esperado:
        raise ValueError('dependência ausente ou divergente')
    return p


def suporte(raiz, core, dep, mapa, tmp):
    """Prepara apenas a dependência exigida na pasta da sessão."""
    pasta = raiz / 'userdata/roms/fbneo'
    if dep == 'neogeo':
        if core == 'fbneo':
            bios = raiz / 'userdata/bios/neogeo.zip'
            if not local(raiz, bios) or sha(bios) != mapa['neogeo']:
                raise ValueError('BIOS divergente')
            return
        fonte = auxiliar(pasta, *mapa['legado'])
        chips = componentes(fonte)
        if len(chips) != len(LEGADO):
            raise ValueError('BIOS incompleta')
        with zipfile.ZipFile(tmp / 'neogeo.zip', 'x') as z:
            for crc, bruto in chips.items():
                nome = LEGADO[crc][1 if core == 'mame078plus' else 2]
                if nome:
                    z.writestr(nome, bruto)
    elif dep is not None:
        pai, arquivo, esperado = dep
        if not re.fullmatch(r'[a-z0-9_+-]{1,64}', pai):
            raise ValueError('pai inválido')
        fonte = auxiliar(pasta, arquivo, esperado)
        destino = tmp / (pai + '.zip')
        shutil.copyfile(fonte, destino)
        if sha(destino) != esperado:
            raise ValueError('pai divergente')


def sha(p):
    """Lê um arquivo regular sem depender de metadados laterais."""
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def local(raiz, p):
    """Veda arquivos externos e links na árvore de dados."""
    return (
        p.is_relative_to(raiz)
        and p.resolve() == p
        and p.is_file()
        and p.stat().st_nlink == 1
    )


def candidatos(raiz, rom, mapa):
    """Seleciona rotas com núcleo disponível."""
    if mapa['versao'] != 44:
        raise ValueError('mapa incompatível')
    chave = sha(rom)
    for core, curto, tipo, dep in mapa['rotas'].get(chave, []):
        if (
            core not in CORES
            or not re.fullmatch(r'[a-z0-9_+-]{1,64}', curto)
            or tipo not in ('zip', '7z')
            or (
                not isinstance(dep, list)
                and dep not in (None, 'neogeo')
            )
        ):
            raise ValueError('rota inválida')
        if not (
            raiz / f'usr/lib/libretro/{core}_libretro.so'
        ).is_file():
            continue
        yield core, curto + '.' + tipo, chave, dep


def argumentos(rom, args, core=None):
    """Encaminha controles e XML sem usar shell."""
    if (
        args.count('-system') != 1
        or '-rom' in args
        or '-core' in args
        or '-emulator' in args
    ):
        raise ValueError('argumentos incompatíveis')
    i = args.index('-system') + 1
    if args[i : i + 1] != ['fbneo']:
        raise ValueError('sistema incorreto')
    cmd = ['batocera-launch', '-rom', str(rom), *args]
    if core:
        cmd[i + 3] = 'fbneo' if core == 'fbneo' else 'mame'
        cmd.extend(['-emulator', 'libretro', '-core', core])
    return cmd


def preparar(raiz, rom, args, tmp):
    """Tenta núcleos na ordem do mapa até montar sessão íntegra."""
    versao = raiz / 'usr/share/batocera/batocera.version'
    if not re.match(r'^44(?:\D|$)', versao.read_text().strip()):
        raise ValueError('versão divergente')
    m = raiz / ES / 'arcade-44.json'
    if not local(raiz, m) or m.stat().st_size > 8 * 1024**2:
        raise ValueError('mapa indisponível')
    mapa = json.loads(m.read_bytes())
    for i, (core, nome, esperado, dep) in enumerate(
        candidatos(raiz, rom, mapa)
    ):
        try:
            pasta_jogo = Path(tmp) / str(i)
            pasta_jogo.mkdir()
            suporte(raiz, core, dep, mapa, pasta_jogo)
            curto = pasta_jogo / nome
            if nome == rom.name and not dep:
                curto = rom
            else:
                shutil.copyfile(rom, curto)
                if sha(curto) != esperado:
                    raise ValueError('conteúdo alterado')
            return argumentos(curto, args, core)
        except (
            ValueError,
            KeyError,
            TypeError,
            zipfile.BadZipFile,
        ) as erro:
            print('Arcade:', erro, file=sys.stderr)
    raise ValueError('sem correspondência, núcleo ou BIOS')


@contextmanager
def sessao(raiz, rom, args):
    """Retém a pasta privada até a saída. Nunca repete um jogo
    já iniciado, inclusive se o processo encerrar com erro.
    """
    pasta = raiz / 'userdata/roms/fbneo'
    if not local(pasta, rom):
        raise ValueError('caminho fora do acervo')
    cmd = argumentos(rom, args)
    with ExitStack() as pilha:
        for volume in ('tmp', 'userdata/system'):
            try:
                base = raiz / volume
                if base.resolve() != base:
                    continue
                if (
                    rom.stat().st_size + 128 * 1024**2
                    > shutil.disk_usage(base).free
                ):
                    continue
                tmp = pilha.enter_context(
                    tempfile.TemporaryDirectory(
                        prefix='.retrodata-arcade-', dir=base
                    )
                )
                cmd = preparar(raiz, rom, args, tmp)
                print(
                    'Arcade:',
                    cmd[-1],
                    Path(cmd[2]).name,
                    file=sys.stderr,
                )
                break
            except OSError as erro:
                print('Arcade:', erro, file=sys.stderr)
            except (
                ValueError,
                KeyError,
                TypeError,
                AttributeError,
            ) as erro:
                print('Arcade:', erro, file=sys.stderr)
                break
        if '-core' not in cmd:
            print('Arcade: rota nativa', file=sys.stderr)
        yield cmd


def verificar(raiz):
    """Simula cada seleção do catálogo sem iniciar nenhum emulador."""
    from xml.etree import ElementTree as ET

    pasta = raiz / 'userdata/roms/fbneo'
    arquivo = pasta / 'gamelist.xml'
    if (
        not local(pasta, arquivo)
        or arquivo.stat().st_size > 32 * 1024**2
    ):
        raise ValueError('catálogo inválido')
    bruto = arquivo.read_bytes()
    if b'<!DOCTYPE' in bruto.upper():
        raise ValueError('DTD recusado')
    try:
        jogos = ET.fromstring(bruto.decode('utf-8-sig')).findall(
            'game'
        )
    except ET.ParseError as erro:
        raise ValueError('XML inválido') from erro
    if not jogos:
        raise ValueError('catálogo vazio')
    falhas = 0
    for jogo in jogos:
        caminho = jogo.findtext('path', '')
        item = {'arquivo': caminho, 'rota': None}
        try:
            with sessao(
                raiz, pasta / caminho, ['-system', 'fbneo']
            ) as cmd:
                if '-core' in cmd:
                    item.update(rota=cmd[-1], nome=Path(cmd[2]).name)
        except (OSError, ValueError) as erro:
            item['falha'] = str(erro)
        falhas += item['rota'] is None
        print(json.dumps(item, ensure_ascii=False))
    return 3 if falhas else 0


def main():
    """Aguarda o término do núcleo antes de liberar o ZIP privado."""
    try:
        if sys.argv[1:] == ['--verificar']:
            return verificar(Path('/'))
        rom = Path(sys.argv[1])
        args = sys.argv[2:]
        with sessao(Path('/'), rom, args) as cmd:
            return subprocess.run(cmd, check=False).returncode
    except (OSError, ValueError, IndexError) as erro:
        print(f'Arcade: {erro}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())

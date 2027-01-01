# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso sob licença, sem garantia.
"""Verifica a seleção do Git na raiz, sem abrir jogos ou executar lançadores."""
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path, PurePosixPath

SISTEMAS = 'fbneo megadrive n64 nes ps2 psx snes windows'.split()
ES = 'system/configs/emulationstation/'
COLECOES = ES + 'collections/'
WINDOWS = 'roms/windows/'
FIXOS = {
    'roms/NormalizaNomesROMs.ps1', 'roms/bindBRs.ps1', 'roms/brs.json',
    'roms/fbneo/rename.neogeo.ps1', WINDOWS + 'windows.launcher.sh',
    WINDOWS + 'Broforce (BR)/launch.sh',
}
VEDADOS = set((
    '7z iso chd bin cue zip rom img cso nes sfc z64 n64 gba smc gdi rvz wbfs pbp rar mdf '
    'exe dll apk nsp xci nds gb gbc mdx gcm wad vpk zso cdi nrg '
    'mp4 mkv webm avi mov wmv mpg mpeg m4v flv m2ts ogv mp3 ogg flac wav opus wma m4a '
    'aac mid midi mod xm it s3m aiff aif log tmp jsonl bak old ffs_db ffs_lock'
).split())
LOCAIS = ('bios/', 'music/', 'videos/', 'media/', 'saves/', 'screenshots/', 'recordings/',
          '.retrodata-local/', 'system/logs/', 'system/.ssh/', 'system/.retrodata-',
          'system/winecache/', 'system/retrodata44.pyz', 'system/services/retrodata44')


def git(*args, entrada=b'', ok=(0,)):
    # check-ignore rejeita o modo literal herdado de alguns clientes de Git.
    ambiente = os.environ.copy()
    if args[0] == 'check-ignore':
        for chave in ('LITERAL', 'GLOB', 'NOGLOB', 'ICASE'):
            ambiente.pop(f'GIT_{chave}_PATHSPECS', None)
    proc = subprocess.run(['git', '--no-optional-locks', *args], input=entrada,
                          stdout=subprocess.PIPE, env=ambiente)
    if proc.returncode not in ok:
        raise ValueError(f'Git falhou em {args[0]}')
    return proc.stdout


def indice():
    itens = {}
    for linha in git('ls-files', '--stage', '-z').decode().split('\0'):
        if linha:
            info, nome = linha.split('\t', 1)
            modo, oid, fase = info.split()
            if fase != '0' or modo not in ('100644', '100755'):
                raise ValueError(f'Conflito ou tipo inesperado em {nome}')
            itens[nome] = (modo, oid)
    return itens


def ler(itens, nomes):
    """Lê objetos do índice em lote, inclusive quando só parte da edição foi preparada."""
    chaves = [itens[n][1] for n in nomes]
    dados = io.BytesIO(git('cat-file', '--batch', entrada=''.join(k + '\n' for k in chaves).encode()))
    arquivos = {}
    for nome, chave in zip(nomes, chaves):
        oid, tipo, tamanho = dados.readline().decode().split()
        if oid != chave or tipo != 'blob':
            raise ValueError(nome)
        arquivos[nome] = dados.read(int(tamanho))
        if dados.read(1) != b'\n':
            raise ValueError(nome)
    return arquivos


def portateis():
    necessarios = FIXOS | {'.gitattributes', '.gitignore', '.githooks/conferir.py',
                          '.githooks/pre-commit', 'system/batocera.conf', COLECOES + 'retrodata.json'}
    for nome in ('fliperamas', 'boa-historia', 'tem-campanha'):
        necessarios.add(COLECOES + 'custom-' + nome + '.cfg')
    for sistema in SISTEMAS:
        pasta = f'roms/{sistema}/'
        necessarios.update({pasta + 'gamelist.xml', pasta + sistema + '_gamestick.csv'})
        if sistema != 'n64':
            necessarios.update({pasta + sistema + '.xml', pasta + 'metadata.txt'})
        if sistema in ('windows', 'fbneo'):
            necessarios.add(pasta + sistema + '_export.csv')
    for filtro in ('anime', 'xbrz'):
        necessarios.add(f'shaders/configs/retrodata-{filtro}/rendering-defaults.yml')
    for pasta, tipos in [('scripts', '.cmd .py .ps1 .sh .bat'), ('config', '.json .common .toml'),
                          ('tests', '.py'), (ES, '.cfg .json .py .sh'), (COLECOES, '.cfg .json')]:
        for arquivo in Path(pasta).iterdir():
            if arquivo.suffix.lower() in tipos.split() and arquivo.is_file():
                necessarios.add(arquivo.as_posix())
    return necessarios


def ignorados(nomes):
    linhas = git('check-ignore', '--no-index', '-z', '--stdin', ok=(0, 1),
                 entrada=('\0'.join(sorted(nomes)) + '\0').encode())
    return set(linhas.decode().split('\0')) - {''}


def destinos(xml):
    mapas = {}
    pcs = set()
    for jogo in ET.fromstring(xml).findall('game'):
        caminho = PurePosixPath(jogo.findtext('path') or '')
        if (len(caminho.parts) != 2 or caminho.suffix != '.pc' or '..' in caminho.parts
                or '\\' in str(caminho) or caminho.is_absolute()):
            raise ValueError(f'Encaminhador inválido em {caminho}')
        pc = WINDOWS + str(caminho)
        pcs.add(pc)
        if jogo.get('id') == '81459':
            continue
        pasta = caminho.parts[0]
        mapa = WINDOWS + pasta + '/' + pasta + '.sha256.json'
        if mapa in mapas:
            raise ValueError(f'Mapa ambíguo em {pasta}')
        mapas[mapa] = pc
    return pcs, mapas


def folhas(mapa):
    for nome, valor in mapa.items():
        if not nome or nome in ('.', '..') or re.search(r'[/\\:]', nome):
            raise ValueError('Nome inválido em mapa de integridade')
        if isinstance(valor, dict) and valor:
            yield from folhas(valor)
        elif isinstance(valor, str) and re.fullmatch('[0-9a-f]{64}', valor):
            yield Path(nome).suffix.lower()
        else:
            raise ValueError('Mapa SHA-256 inválido')


def conferir():
    git_vazio = git('hash-object', '--stdin').decode().strip()
    itens = indice()
    manifesto = COLECOES + 'retrodata.json'
    catalogo = WINDOWS + 'gamelist.xml'
    base = ler(itens, [manifesto, catalogo, '.gitignore'])
    colecoes = json.loads(base[manifesto])
    if not colecoes or any(not re.fullmatch(r'custom-[^/\\]+\.cfg', n) for n in colecoes):
        raise ValueError('Índice de coleções inválido')
    pcs, mapas = destinos(base[catalogo])
    obrigatorios = portateis() | pcs | set(mapas) | {COLECOES + n for n in colecoes}
    erros = [f'Fora do índice {n}' for n in sorted(obrigatorios - itens.keys())]
    removidos = git('diff', '--cached', '--name-only', '--diff-filter=D', '-z', '--',
                    'scripts', 'config', 'system', 'tests', 'shaders', 'roms/windows').decode()
    for nome in removidos.split('\0'):
        if nome.startswith(COLECOES + 'custom-') and Path(nome).name not in colecoes:
            continue
        if nome.endswith(('.py', '.ps1', '.sh', '.cmd', '.json', '.pc', '.yml', '.cfg', '.common')):
            erros.append(f'Remoção de recurso reutilizável {nome}')
    novos = git('ls-files', '--others', '--exclude-standard', '-z', '--', 'roms').decode()
    for nome in novos.split('\0'):
        if nome and not nome.endswith('/.gitkeep'):
            erros.append(f'Recurso sem revisão em roms {nome}')
    for n, (modo, _) in itens.items():
        chave = n.lower()
        if n.endswith('/.gitkeep') and itens[n][1] == git_vazio:
            continue
        if chave.startswith(LOCAIS) or chave.split('.')[-1] in VEDADOS:
            erros.append(f'Conteúdo local {n}')
        elif chave.startswith('roms/') and n not in obrigatorios:
            if not re.fullmatch(r'roms/[^/]+/media/.+\.(png|jpg)', n):
                erros.append(f'Fora da lista permitida {n}')
        if (n in pcs or n.endswith('.sh') or n == '.githooks/pre-commit') and modo != '100755':
            erros.append(f'Falta permissão de execução {n}')
    if erros:
        raise ValueError('\n'.join(erros))
    blobs = ler(itens, sorted(set(mapas) | set(mapas.values()) | {COLECOES + n for n in colecoes}))
    for nome, sha in colecoes.items():
        if hashlib.sha256(blobs[COLECOES + nome]).hexdigest() != sha:
            raise ValueError(f'Coleção divergente do índice {nome}')
    for nome, pc in mapas.items():
        mapa = json.loads(blobs[nome])
        if (sorted(folhas(mapa)) != ['.exe', '.pc']
                or mapa.get(Path(pc).name) != hashlib.sha256(blobs[pc]).hexdigest()):
            raise ValueError(f'Mapa divergente do lançador {nome}')
    if Path('.gitignore').read_bytes().replace(b'\r\n', b'\n') != base['.gitignore']:
        raise ValueError('Prepare também a edição de .gitignore para conferir a mesma seleção')
    sondas = {'roms/nes/jogo', 'roms/psx/disco.cue', 'roms/fbneo/jogo.7z',
              'roms/windows/Jogo/dados.ini', 'roms/ps2/media/trailer.mp4',
              'bios/teste', 'music/faixa', '.retrodata-local/relatorio.json',
              'system/logs/diagnostico.json', 'trailer.webm', 'faixa.flac'}
    divergentes = ignorados(obrigatorios | sondas) ^ sondas
    if divergentes:
        raise ValueError('Revise .gitignore para ' + ', '.join(sorted(divergentes)))
    total = sum(n.startswith(COLECOES) and n.endswith('.cfg') for n in itens)
    print(f'Git conferido. {total} coleções ({len(colecoes)} geridas), {len(pcs)} lançadores, {len(mapas)} mapas.')


if __name__ == '__main__':
    try:
        conferir()
    except (OSError, KeyError, TypeError, AttributeError, ValueError, ET.ParseError) as erro:
        sys.exit(f'Falha na conferência do Git. {erro}')

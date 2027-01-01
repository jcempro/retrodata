# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia.
"""Auditoria e rotas de arcade no Batocera 44."""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
import zlib
from collections import Counter, defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET

from catalogo import Catalogo, exigir, filho
from midias import assinatura

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / 'system/configs/emulationstation'))
REV = 'a251c76229f1637e433b93e29845039752771b6d'
SHA = (
    '66518d687aba86d4bbe69da1fb89e63493ead30a694cf9b9f4cffa15637dbba1'
)
URL = (
    f'https://raw.githubusercontent.com/libretro/FBNeo/{REV}/dats/'
    'FinalBurn%20Neo%20%28ClrMame%20Pro%20XML%2C%20Arcade%20only%29.dat'
)


def obter_dat(raiz, baixar, core='fbneo'):
    """Verifica o DAT público pela revisão e SHA-256."""
    nome, sha, url = DATS[core]
    caminho = filho(raiz, '.retrodata-local/' + nome)
    if baixar and not caminho.exists():
        from urllib.request import urlopen

        with urlopen(url, timeout=60) as resposta:
            dados = resposta.read(32000000)
        exigir(
            hashlib.sha256(dados).hexdigest() == sha,
            'DAT recebido divergente',
        )
        caminho.parent.mkdir(exist_ok=True, parents=True)
        salvar(caminho, dados, None)
    dados = caminho.read_bytes()
    exigir(
        hashlib.sha256(dados).hexdigest() == sha,
        'DAT local divergente',
    )
    return ET.fromstring(dados)


def chave(itens):
    """Contabiliza tamanho, CRC e multiplicidade."""
    return tuple(sorted((t, h) for _, t, h in itens))


def indexar(dat):
    """Indexa conjuntos completos e frações próprias de split."""
    jogos, indice = {}, defaultdict(list)
    for g in dat.findall('game'):
        nome = g.attrib['name']
        exigir(nome not in jogos, nome)
        itens, proprios = [], []
        for rom in g.findall('rom'):
            a = rom.attrib
            if a.get('status') == 'nodump' or not a.get('crc'):
                continue
            item = a['name'], int(a['size']), a['crc'].lower()
            itens.append(item)
            if 'merge' not in a:
                proprios.append(item)
        jogos[nome] = g
        for modo, membros in [
            ('completo', itens),
            ('split', proprios),
        ]:
            if membros and (
                modo != 'split' or len(membros) < len(itens)
            ):
                indice[chave(membros)].append(
                    (nome, modo, sorted(membros))
                )
    return jogos, indice


def executavel7():
    """Localiza o 7-Zip nativo."""
    if os.name == 'nt':
        padrao = Path('C:/Program Files/7-Zip/7z.exe')
        if padrao.is_file():
            return str(padrao)
        nomes = ('7z.exe', '7zz.exe')
    else:
        nomes = ('7zz', '7z', '7za')
    for nome in nomes:
        binario = shutil.which(nome)
        if binario and Path(binario).is_absolute():
            return binario
    if sys.platform.startswith('linux'):
        p = filho(RAIZ, '.retrodata-local/7zip-linux/7zz')
        if p.is_file() and os.access(p, os.X_OK):
            # Executável x64 do pacote oficial 26.07.
            esperado = (
                '8e9f57e616fb166609aef388eef3908f'
                'd9e4c319d78506e3800db75e85fb7ceb'
            )
            exigir(
                hashlib.sha256(p.read_bytes()).hexdigest()
                == esperado,
                '7-Zip privado divergente',
            )
            return str(p)
    raise ValueError('Instale 7-Zip nativo e inclua no PATH')


def sete(p, *opcoes):
    """Chama 7-Zip sem shell, prompt, curingas ou extração."""
    exe = executavel7()
    proc = subprocess.run(
        [str(exe), *opcoes, '-sccUTF-8', '-spd', '--', str(p)],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        timeout=180,
    )
    exigir(
        proc.returncode == 0, f'erro 7z {proc.returncode} em {p.name}'
    )
    return proc.stdout.decode('utf-8-sig')


def listar7(p):
    """Exige tamanho, CRC e membros sem criptografia."""
    texto = sete(p, 'l', '-slt', '-ba')
    membros = []
    for bloco in re.split(r'\r?\n\r?\n', texto.strip()):
        campos = dict(
            linha.split(' = ', 1)
            for linha in bloco.splitlines()
            if ' = ' in linha
        )
        nome = campos['Path']
        if campos.get('Attributes', '').startswith('D'):
            continue
        partes = nome.replace('\\', '/').split('/')
        exigir(
            not any(x in ('', '.', '..') for x in partes)
            and ':' not in nome
            and campos.get('Encrypted') == '-'
            and re.fullmatch('[0-9A-Fa-f]{8}', campos['CRC']),
            nome,
        )
        membros.append(
            (
                '/'.join(partes),
                int(campos['Size']),
                campos['CRC'].lower(),
            )
        )
    return membros


def examinar(p, testar):
    """Distingue formato, diretório e teste integral."""
    with p.open('rb') as entrada:
        cab = entrada.read(6)
    if cab.startswith(b'PK\x03\x04'):
        with zipfile.ZipFile(p) as z:
            exigir(
                len(z.infolist()) <= 4096
                and not any(
                    m.flag_bits & 1 or (m.is_dir() and m.file_size)
                    for m in z.infolist()
                ),
                'estrutura ZIP inválida',
            )
            itens = [
                (m.filename, m.file_size, f'{m.CRC:08x}')
                for m in z.infolist()
                if not m.is_dir()
            ]
            exigir(
                0 < sum(t for _, t, _ in itens) <= 1024**3,
                'tamanho ZIP fora do limite',
            )
            if testar:
                exigir(z.testzip() is None, 'CRC inválido')
        return 'zip', itens
    if cab == b'7z\xbc\xaf\x27\x1c':
        itens = listar7(p)
        exigir(
            0 < sum(t for _, t, _ in itens) <= 1024**3,
            'tamanho 7z fora do limite',
        )
        if testar:
            sete(p, 't')
        return '7z', itens
    return cab[:3].decode('ascii', 'replace'), []


def identificar(itens, jogos, indice):
    """Exige assinatura unívoca e separa diferenças de nomes."""
    opcoes = indice.get(chave(itens), [])
    exatos = [op for op in opcoes if op[2] == sorted(itens)]
    if len(exatos or opcoes) != 1:
        return dict(
            estado='ambiguo' if opcoes else 'sem-correspondencia',
            candidatos=sorted({op[0] for op in opcoes}),
        )
    nome, modo, _ = (exatos or opcoes)[0]
    g = jogos[nome]
    return dict(
        estado='exato' if exatos else 'nomes-internos',
        conjunto=nome,
        modo=modo,
        pai=g.get('cloneof'),
        dependencia=g.get('romof'),
        ano=g.findtext('year'),
        titulo=g.findtext('description'),
    )


def auditar(raiz, dat, testar):
    """Relata pendências por jogo sem alterar pacotes."""
    jogos, indice = indexar(dat)
    pasta = filho(raiz, 'roms/fbneo')
    cat = Catalogo(filho(pasta, 'gamelist.xml').read_bytes())
    for jogo in cat.games:
        p = filho(pasta, jogo['path'])
        try:
            antes = assinatura(p)
            tipo, itens = examinar(p, testar)
            exigir(antes == assinatura(p), 'arquivo mudou')
            info = (
                identificar(itens, jogos, indice)
                if itens
                else {'estado': 'formato'}
            )
            if 'conjunto' in info:
                info['nome_correto'] = (
                    p.name == info['conjunto'] + '.' + tipo
                )
            yield dict(
                arquivo=jogo['path'],
                formato=tipo,
                crc_testado=bool(itens and testar),
                **info,
            )
        except (
            zlib.error,
            OSError,
            ValueError,
            RuntimeError,
            KeyError,
            zipfile.BadZipFile,
            subprocess.TimeoutExpired,
        ) as erro:
            yield dict(
                arquivo=jogo['path'], estado='erro', motivo=str(erro)
            )


def cruzar(dados):
    """Distingue identidade, nome de carga, pais e BIOS."""
    validos = defaultdict(list)
    for item in dados:
        if item['estado'] == 'exato' and item.get('crc_testado'):
            validos[item['conjunto']].append(item)
    for item in dados:
        if 'conjunto' not in item:
            continue
        item['nome_sugerido'] = (
            item['conjunto'] + '.' + item['formato']
        )
        item['conflito'] = len(validos[item['conjunto']]) > 1
        # Hash não prova que o núcleo encontre o nome.
        item['relacoes'] = {}
        for nome in {item['pai'], item['dependencia']} - {None}:
            presentes = validos.get(nome, [])
            if len(presentes) == 1:
                estado = (
                    'nome-local'
                    if presentes[0]['nome_correto']
                    else 'nome-divergente'
                )
            else:
                estado = (
                    'ambiguo'
                    if presentes
                    else 'nao-confirmado-no-catalogo'
                )
            item['relacoes'][nome] = estado
    return dados


# Catálogos das revisões empacotadas pelo Batocera 44.
DATS = {
    'fbneo': ('FBNeo-44.dat', SHA, URL),
    'mame078plus': (
        'verificacao-v44/mameplus44.dat',
        '9bd04ee46bb6848e29fb96bbdfef4e3399a3bf380366c32074492f056039f0e0',
        'https://raw.githubusercontent.com/libretro/mame2003-plus-libretro/'
        '5da0428c7f9536577febfa092543c98d3b5767b4/metadata/mame2003-plus.xml',
    ),
    'imame4all': (
        'verificacao-v44/mame0.dat',
        '696b3a91669c5478cf3604f20f167b98601b538bc3f6dd270d0a164d7ffe53cf',
        'https://raw.githubusercontent.com/libretro/mame2000-libretro/'
        '181b42e5da0d2f0c7a2e59244f23633ed594de2e/metadata/MAME%200.37b5%20XML.dat',
    ),
}


def indice_rotas(dat, split=None):
    """Indexa jogos completos, inclusive clones não mesclados.
    Separa BIOS externa. Não aprova split sem os chips do pai.
    """
    jogos = {g.get('name'): g for g in dat.findall('game')}
    indice = defaultdict(list)
    for nome, g in jogos.items():
        if (
            g.get('isbios')
            or g.get('runnable') == 'no'
            or g.find('disk') is not None
            or g.find('device_ref') is not None
            or not re.fullmatch(r'[a-z0-9_+-]+', nome)
        ):
            continue
        dep = g.get('romof')
        if dep and dep != 'neogeo':
            if dep != g.get('cloneof') or dep not in jogos:
                continue
            dep = jogos[dep].get('romof')
        if dep not in (None, 'neogeo'):
            continue
        bios = (
            {r.get('crc') for r in jogos['neogeo'].findall('rom')}
            if dep and 'neogeo' in jogos
            else set()
        )
        membros = [
            r
            for r in g.findall('rom')
            if r.get('status') != 'nodump'
            and not (r.get('merge') and r.get('crc') in bios)
        ]
        if not membros or any(not r.get('crc') for r in membros):
            continue
        chips = Counter(
            (int(r.get('size')), r.get('crc').lower())
            for r in membros
        )
        nomes = {
            r.get('name').casefold(): (
                int(r.get('size')),
                r.get('crc').lower(),
            )
            for r in membros
        }
        indice[min(chips)].append((nome, chips, nomes, dep))
        pai = g.get('cloneof')
        if (
            split is not None
            and pai
            and not dep
            and g.get('romof') == pai
        ):
            proprios = Counter(
                (int(r.get('size')), r.get('crc').lower())
                for r in membros
                if not r.get('merge')
            )
            if proprios and proprios != chips:
                split[min(proprios)].append(
                    (nome, pai, proprios, chips)
                )
    return indice


def escolher(itens, indice):
    """Exige todos os chips com multiplicidade e uma única máquina.
    Um arquivo com extras não pode sombrear um chip pelo nome.
    """
    encontrados = Counter(chave(itens))
    completos = []
    for k in encontrados:
        for nome, chips, nomes, dep in indice.get(k, ()):
            if not chips <= encontrados:
                continue
            if chips != encontrados and len(chips) < 2:
                continue
            if any(
                n.casefold() in nomes
                and nomes[n.casefold()] != (t, c)
                for n, t, c in itens
            ):
                continue
            completos.append((nome, dep, chips == encontrados))
    melhores = [x for x in completos if x[2]] or completos
    if len(melhores) == 1:
        return melhores[0]
    return None


def salvar(p, bruto, anterior):
    """Publica em um só volume. Aborta se outro processo editou."""
    import os
    import tempfile

    with tempfile.NamedTemporaryFile(
        dir=p.parent, delete=False
    ) as tmp:
        caminho = Path(tmp.name)
        try:
            tmp.write(bruto)
            tmp.flush()
            os.fsync(tmp.fileno())
        except BaseException:
            tmp.close()
            caminho.unlink(missing_ok=True)
            raise
    try:
        exigir(caminho.read_bytes() == bruto, 'gravação incompleta')
        exigir(
            (p.read_bytes() if p.exists() else None) == anterior,
            'edição concorrente',
        )
        caminho.replace(p)
    finally:
        caminho.unlink(missing_ok=True)


def serializar(dados):
    """Usa bytes idênticos no pacote e na publicação local."""
    return (
        json.dumps(
            dados,
            ensure_ascii=False,
            sort_keys=True,
            indent=1,
        )
        + '\n'
    ).encode()


def publicar(p, dados):
    """Poupa escrita de relatório e mapa na segunda aplicação."""
    bruto = serializar(dados)
    anterior = p.read_bytes() if p.exists() else None
    if anterior != bruto:
        salvar(p, bruto, anterior)


def completar(pendentes, splits, fontes, mapa, relatorio):
    """Só aceita split se o pai integral fornece cada chip ausente."""
    for nome, (chave_rom, chips) in pendentes.items():
        for core, indice in splits.items():
            pares = set()
            for k in chips:
                for curto, pai, proprios, todos in indice.get(k, ()):
                    if not proprios <= chips < todos:
                        continue
                    for arq, sha, conteudo in fontes[core, pai]:
                        if todos - chips <= conteudo:
                            pares.add((curto, pai, arq, sha))
            if len(pares) == 1:
                curto, pai, arq, sha = pares.pop()
                rota = [core, curto, 'zip', [pai, arq, sha]]
                mapa[chave_rom] = [rota]
                relatorio[nome] = rota + ['split']
                break


def rotas(
    raiz, baixar=False, gravar=False, recompor=False, *, entregar=None
):
    """Gera índice por conteúdo sem incorporar binários."""
    from midias import digest

    indices, splits = {}, {}
    fontes, pendentes = defaultdict(list), {}
    doador = None
    adiados = {}
    from retrodata_arcade import LEGADO, componentes

    for core in DATS:
        try:
            splits[core] = defaultdict(list)
            indices[core] = indice_rotas(
                obter_dat(raiz, baixar, core), splits[core]
            )
        except (
            zlib.error,
            OSError,
            ValueError,
            ET.ParseError,
        ) as erro:
            print(core, erro, file=sys.stderr)
    exigir(indices, 'nenhum DAT verificado')
    pasta = filho(raiz, 'roms/fbneo')
    cat = Catalogo(filho(pasta, 'gamelist.xml').read_bytes())
    bios = filho(raiz, 'bios/neogeo.zip')
    perfil = json.loads(
        filho(raiz, 'config/bios-44.json').read_bytes()
    )
    esperado = perfil['sistemas']['neogeo']['bios/neogeo.zip']
    neo = None
    if (
        bios.is_file()
        and bios.stat().st_size <= 16 * 1024**2
        and hashlib.md5(
            bios.read_bytes(), usedforsecurity=False
        ).hexdigest()
        in esperado
    ):
        neo = digest(bios)
    mapa, relatorio = {}, {}
    for jogo in cat.games:
        nome = jogo['path']
        try:
            p = filho(pasta, nome)
            antes = assinatura(p)
            tipo, itens = examinar(p, True)
            if not itens:
                relatorio[nome] = 'formato ' + tipo
                continue
            nomes = [n.casefold() for n, _, _ in itens]
            if any(n.endswith(('.cp2', '.mvs')) for n in nomes):
                relatorio[nome] = 'MVS/CP2 interno'
                continue
            exigir(
                len(set(nomes)) == len(nomes)
                and all(
                    '/' not in n and '\\' not in n for n in nomes
                ),
                'membros aninhados ou repetidos',
            )
            opcoes = []
            legadas = []
            chips = Counter(chave(itens))
            if (
                tipo == 'zip'
                and not doador
                and {c for t, c in chips} >= set(LEGADO)
            ):
                if len(componentes(p)) == len(LEGADO):
                    doador = [p.name, digest(p)]
            motivo = 'sem composição completa unívoca'
            for core, indice in indices.items():
                if tipo != 'zip' and core != 'fbneo':
                    continue
                solucao = escolher(itens, indice)
                if solucao is None:
                    continue
                curto, dep, exato = solucao
                if dep and (
                    not neo if core == 'fbneo' else not doador
                ):
                    if core != 'fbneo':
                        legadas.append(
                            [core, curto, tipo, dep, exato]
                        )
                    motivo = 'requer BIOS específica ' + core
                    continue
                opcoes.append([core, curto, tipo, dep, exato])
            if not opcoes:
                if tipo == 'zip':
                    sha = digest(p)
                    exigir(assinatura(p) == antes, 'arquivo mudou')
                    if legadas:
                        adiados[nome] = sha, legadas
                    pendentes[nome] = sha, chips
                relatorio[nome] = motivo
                continue
            opcoes.sort(key=lambda x: not x[4])
            sha = digest(p)
            exigir(assinatura(p) == antes, 'arquivo mudou')
            mapa[sha] = [x[:4] for x in opcoes]
            for core, curto, ext, dep, _ in opcoes:
                if ext == 'zip' and not dep:
                    fontes[core, curto].append((p.name, sha, chips))
            relatorio[nome] = opcoes[0]
        except (
            zlib.error,
            OSError,
            RuntimeError,
            ValueError,
            KeyError,
            EOFError,
            zipfile.BadZipFile,
            subprocess.TimeoutExpired,
        ) as erro:
            relatorio[nome] = 'erro: ' + str(erro)
    if doador:
        for nome, (sha, ops) in adiados.items():
            ops.sort(key=lambda x: not x[4])
            mapa[sha] = [x[:4] for x in ops]
            relatorio[nome] = ops[0]
            pendentes.pop(nome, None)
    completar(pendentes, splits, fontes, mapa, relatorio)
    receitas = {}
    destino = filho(
        raiz, 'system/configs/emulationstation/arcade-44.json'
    )
    anterior = (
        json.loads(destino.read_bytes())
        if gravar and destino.exists()
        else {}
    )
    if recompor or anterior.get('receitas'):
        from recompor import recuperar, referencias

        refs = referencias(raiz, baixar, salvar)
        receitas = recuperar(
            raiz,
            relatorio,
            mapa,
            neo,
            doador,
            refs,
            obter_dat,
            listar7,
        )
    if gravar:
        exigir(
            len(indices) == len(DATS) and mapa,
            'publicação sem DAT ou rotas',
        )
        if anterior:
            antigos = anterior['rotas']
            exigir(
                not (antigos.keys() - mapa.keys()),
                'perda de rotas, publicação cancelada',
            )
        dados = dict(
            versao=44,
            neogeo=neo,
            legado=doador,
            rotas=mapa,
            receitas=receitas,
        )
        if entregar:
            entregar(dados, relatorio)
        else:
            publicar(destino, dados)
            publicar(
                filho(raiz, '.retrodata-local/rotas-44.json'),
                relatorio,
            )
    return relatorio


def versoes(raiz):
    """Impressões da entrega sem jogos nem segredos."""
    saida = {}
    for glob in (
        'roms/windows/windows.launcher.sh',
        'roms/windows/*/*.pc',
        'system/configs/emulationstation/collections/custom-*.cfg',
        'system/configs/emulationstation/collections/retrodata.json',
        'scripts/*.py',
        'scripts/*.ps1',
        'scripts/*.cmd',
        'roms/*.ps1',
        'config/*.json',
        'config/*.common',
        'shaders/configs/retrodata-*/rendering-defaults.yml',
    ):
        for p in raiz.glob(glob):
            if '[81459]' in p.name:
                continue
            rel = p.relative_to(raiz).as_posix()
            b = filho(raiz, rel).read_bytes()
            if rel.endswith('.py'):
                compile(b, rel, 'exec')
            elif rel.endswith('.json'):
                json.loads(b)
            saida[rel] = hashlib.sha256(b).hexdigest()
    return serializar(saida)


def pacote(raiz, *, mapa=None):
    """Empacota o perfil, as pontes e o diagnóstico sem jogos."""
    from io import BytesIO

    from perfil_tv import ARCADE, ES, EXTRAS

    memoria = BytesIO()
    with zipfile.ZipFile(memoria, 'w') as z:
        membros = {
            '__main__.py': ES + 'perfil_tv.py',
            **{n: n for n in ARCADE},
            **EXTRAS,
            'versoes.json': 'versoes.json',
        }
        for alvo, nome in membros.items():
            origem = filho(raiz, nome)
            if alvo == 'versoes.json':
                dados = versoes(raiz)
            elif mapa is not None and nome.endswith('arcade-44.json'):
                dados = mapa
            else:
                dados = origem.read_bytes().replace(b'\r\n', b'\n')
            exigir(
                len(dados) <= 2**20,
                'arquivo excede limite do instalador',
            )
            if nome.endswith('.py'):
                compile(dados, nome, 'exec')
            elif nome.endswith('.json'):
                obj = json.loads(dados)
                exigir(
                    obj.get('rotas')
                    if nome.endswith('arcade-44.json')
                    else obj,
                    'dados ausentes',
                )
            else:
                exigir(
                    ET.fromstring(dados).findtext('system/name')
                    == ('fbneo' if nome in ARCADE else 'windows'),
                    'sobreposição incorreta',
                )
            item = zipfile.ZipInfo(alvo)
            item.create_system = 3
            item.external_attr = 0o100644 << 16
            z.writestr(
                item, dados, compress_type=zipfile.ZIP_DEFLATED
            )
    return memoria.getvalue()


def distribuir(raiz):
    """Gera o instalador sem credenciais ou ROMs."""
    bruto = pacote(raiz)
    p = filho(raiz, '.retrodata-local/retrodata44.pyz')
    p.parent.mkdir(exist_ok=True)
    antes = p.read_bytes() if p.exists() else None
    if antes != bruto:
        salvar(p, bruto, antes)
    print(p, hashlib.sha256(bruto).hexdigest())
    return bruto


def main():
    """Emite JSONL ou resumo. Código 3 indica pendência."""
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--baixar', action='store_true')
    cli.add_argument('--testar', action='store_true')
    cli.add_argument('--jsonl', action='store_true')
    cli.add_argument(
        '--rotas',
        action='store_true',
        help='testar todos os CRCs e DATs',
    )
    cli.add_argument(
        '--publicar',
        action='store_true',
        help='gerar mapa e relatório local',
    )
    cli.add_argument(
        '--pacote',
        action='store_true',
        help='gerar instalador para a TV',
    )
    cli.add_argument(
        '--recompor',
        action='store_true',
        help='validar conversões transitórias',
    )
    args = cli.parse_args()
    if args.recompor and not args.rotas:
        cli.error('--recompor exige --rotas')
    if args.pacote:
        if any(
            (
                args.rotas,
                args.publicar,
                args.testar,
                args.jsonl,
                args.baixar,
            )
        ):
            cli.error('--pacote usa o mapa já publicado')
        distribuir(RAIZ)
        return 0
    if args.publicar and not args.rotas:
        cli.error('--publicar exige --rotas')
    if args.rotas:
        dados = rotas(RAIZ, args.baixar, args.publicar, args.recompor)
        print(
            Counter(
                v[0] if isinstance(v, list) else v
                for v in dados.values()
            )
        )
        return (
            3
            if any(isinstance(v, str) for v in dados.values())
            else 0
        )
    dados = list(
        auditar(RAIZ, obter_dat(RAIZ, args.baixar), args.testar)
    )
    cruzar(dados)
    if args.jsonl:
        for item in dados:
            print(json.dumps(item, ensure_ascii=False))
    else:
        print(Counter(d['estado'] for d in dados))
        print(
            'Nomes divergentes',
            sum(d.get('nome_correto') is False for d in dados),
        )
    return (
        3
        if any(
            d['estado'] != 'exato'
            or not d.get('nome_correto')
            or d.get('relacoes')
            or d.get('conflito')
            or not d.get('crc_testado')
            for d in dados
        )
        else 0
    )


if __name__ == '__main__':
    sys.exit(main())

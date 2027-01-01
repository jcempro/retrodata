# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia.
"""Segunda passagem de arcade. Nenhuma alteração no acervo."""

import errno
import hashlib
import json
import re
import subprocess
import tempfile
import time
import zipfile
import zlib
from collections import defaultdict
from contextlib import contextmanager
from pathlib import Path
from xml.etree import ElementTree as ET

from catalogo import exigir, filho
from midias import digest

FBA_BASE = (
    'https://raw.githubusercontent.com/libretro/fbalpha2012/'
    '0ce31536bef3162fe7e69ff5f555334ec4913cef/svn-current/trunk/src/burn/drv/'
)
FBA_EXTRAS = {
    'd_sailormn.cpp': (
        '5c795952da3472e551f4126e5e026bdc19bd5f2a7d4339ed7c94563780b06502',
        FBA_BASE + 'cave/d_sailormn.cpp',
    ),
    'd_blktiger.cpp': (
        '37bba5aba64db78c38161396a7578210361336d6fac8c44a9fb2445ddcb36c07',
        FBA_BASE + 'pre90s/d_blktiger.cpp',
    ),
    'fbang.cpp': (
        'a8664abe472ffba0e82852ce939efda65899ad846e964bfeeb823de5b5d823de',
        FBA_BASE + 'neogeo/d_neogeo.cpp',
    ),
}
EXTRAS = {
    **FBA_EXTRAS,
    'mame0289lx.zip': (
        'd5d8f40223aef8afddbb846c003402d4e348d07d3a867e6686267895ddbd2817',
        'https://github.com/mamedev/mame/releases/download/mame0289/mame0289lx.zip',
    ),
    'fbacps.tsv.cpp': (
        'f28f31c91ffd8c5b6fe8e4ddccfaa848860afd1cbe8b272ab0d5bcb654e1c07d',
        'https://raw.githubusercontent.com/libretro/fbalpha2012/'
        '0ce31536bef3162fe7e69ff5f555334ec4913cef/svn-current/trunk/src/burn/drv/capcom/d_cps2.cpp',
    ),
    'fba1.cpp': (
        'c81cda9572d93b0c33f3ab41794199ee9f00e1201914047330c8e7636408d6a9',
        'https://raw.githubusercontent.com/libretro/fbalpha2012/'
        '0ce31536bef3162fe7e69ff5f555334ec4913cef/svn-current/trunk/src/burn/drv/capcom/d_cps1.cpp',
    ),
}
PADRAO = ('fbneo', 'mame078plus', 'mame')
FALHAS = (
    OSError,
    ValueError,
    RuntimeError,
    KeyError,
    IndexError,
    EOFError,
    zipfile.BadZipFile,
    zlib.error,
    subprocess.TimeoutExpired,
)


def referencias(raiz, baixar, salvar):
    """Verifica fontes dos drivers. O pacote só leva metadados."""
    from urllib.request import urlopen

    arquivos = {}
    for nome, (chave, url) in EXTRAS.items():
        p = filho(raiz, '.retrodata-local/verificacao-v44/' + nome)
        if baixar and not p.exists():
            with urlopen(url, timeout=60) as f:
                dados = f.read(24 << 20)
            exigir(hashlib.sha256(dados).hexdigest() == chave, nome)
            p.parent.mkdir(parents=True, exist_ok=True)
            salvar(p, dados, None)
        if p.exists():
            exigir(digest(p) == chave, nome)
            arquivos[nome] = p
    return arquivos


def fba(texto):
    """Projeta tabelas literais de máquinas CPS funcionais."""
    tabelas = {}
    for chave, linhas in re.findall(
        r'BurnRomInfo (\w+)RomDesc\[\]\s*=\s*\{(.*?)\};', texto, re.S
    ):
        itens = []
        for linha in linhas.splitlines():
            if not linha.strip() or linha.strip().startswith('//'):
                continue
            m = re.fullmatch(
                r'\s*\{\s*"([^"]+)"\s*,\s*(0x\w+|\d+)\s*,\s*0x([a-fA-F0-9]{8})\s*,([^}]+)\},?\s*(?://.*)?',
                linha,
            )
            if not m:
                itens = []
                break
            if 'BRF_OPT' not in m[4] and 'BRF_NODUMP' not in m[4]:
                itens.append([m[1], int(m[2], 0), m[3].lower(), None])
        if itens:
            tabelas[chave] = itens
    for bloco in re.findall(
        r'struct BurnDriver \w+ = \{(.*?)\};', texto, re.S
    ):
        jogo = re.match(r'\s*"([a-z0-9_+-]+)"', bloco)
        ref = re.search(r'\b(\w+)RomInfo,', bloco)
        if (
            jogo
            and ref
            and ref[1] in tabelas
            and 'BDF_GAME_WORKING' in bloco
        ):
            yield jogo[1], None, tabelas[ref[1]]


def maquinas(p):
    """Lê XML 0.289 em fluxo, sem extrair o arquivo de 300 MiB."""
    with zipfile.ZipFile(p) as z, z.open('mame0289.xml') as f:
        for _, g in ET.iterparse(f):
            if g.tag == 'machine':
                yield g
                g.clear()


def bios_padrao(g, registros):
    """Sem padrão explícito, o MAME usa a primeira BIOS."""
    opcoes = g.findall('biosset')
    if not opcoes:
        return registros
    padroes = [b for b in opcoes if b.get('default') == 'yes']
    if len(padroes) > 1:
        return []
    escolha = (padroes or opcoes)[0].get('name')
    if not escolha or not any(
        r.get('bios') == escolha for r in registros
    ):
        return []
    return [r for r in registros if r.get('bios') in (None, escolha)]


def atual(p, disponiveis, raiz=None):
    """Recusa CHDs e dispositivos externos sem prova de firmware."""
    dev = set()
    validados = {}
    lotes = []
    for g in maquinas(p):
        registros = g.findall('rom')
        if g.get('isdevice') == 'yes' and registros:
            dispositivo = g.get('name')
            dev.add(dispositivo)
            if (
                dispositivo == 'qsound_hle'
                and raiz
                and len(registros) == 1
            ):
                try:
                    bios = filho(raiz, 'bios/qsound.zip')
                    dado = registros[0]
                    with zipfile.ZipFile(bios) as z:
                        m = z.getinfo(dado.attrib['name'])
                        if (
                            m.file_size == int(dado.attrib['size'])
                            and m.file_size < 1 << 20
                            and f'{m.CRC:08x}' == dado.attrib['crc']
                            and hashlib.sha1(
                                z.read(m), usedforsecurity=False
                            ).hexdigest()
                            == dado.attrib['sha1']
                        ):
                            validados[dispositivo] = [
                                'qsound_hle',
                                bios.name,
                                digest(bios),
                            ]
                except FALHAS:
                    continue
        if (
            not registros
            or g.get('runnable') == 'no'
            or g.get('isbios') == 'yes'
            or g.find('disk') is not None
            or g.find('driver') is None
            or g.find('driver').get('status') == 'preliminary'
        ):
            continue
        itens = []
        for r in bios_padrao(g, registros):
            if (
                r.get('optional') == 'yes'
                or r.get('status') == 'nodump'
            ):
                continue
            k = int(r.get('size')), r.get('crc')
            if k not in disponiveis:
                break
            itens.append([r.get('name'), *k, r.get('sha1')])
        else:
            if itens:
                lotes.append(
                    (
                        g.get('name'),
                        itens,
                        {
                            d.get('name')
                            for d in g.findall('device_ref')
                        },
                    )
                )
    for nome, itens, deps in lotes:
        externos = deps & dev
        if not externos:
            yield nome, None, itens
        elif len(externos) == 1 and externos <= validados.keys():
            yield nome, validados[externos.pop()], itens


def suportes(raiz, dat, rt):
    """Associa BIOS após conferir os chips do DAT."""
    pasta = filho(raiz, 'roms/fbneo')
    arquivos = defaultdict(list)
    for p in pasta.iterdir():
        if p.suffix.lower() == '.zip':
            arquivos[p.stem.lower()].append(p)
    resultado = {}
    for g in dat.findall('game'):
        tag = g.get('name')
        if (
            tag == 'neogeo'
            or g.get('runnable') != 'no'
            or len(arquivos.get(tag, ())) != 1
        ):
            continue
        try:
            p = filho(pasta, arquivos[tag][0].name)
            antes = digest(p)
            tem = {
                (
                    *rt.crc(b),
                    hashlib.sha1(
                        b, usedforsecurity=False
                    ).hexdigest(),
                )
                for b in rt.abrir_fonte(p)
            }
            itens = g.findall('rom')
            if (
                itens
                and all(
                    (
                        int(r.attrib['size']),
                        r.attrib['crc'],
                        r.attrib['sha1'],
                    )
                    in tem
                    for r in itens
                )
                and digest(p) == antes
            ):
                resultado[tag] = [tag, p.name, antes]
        except FALHAS:
            continue
    return resultado


def antigos(dat, op, aux=None):
    """Nome e chips obrigatórios do DAT. Separa BIOS já verificada."""
    gs = {g.get('name'): g for g in dat.findall('game')}
    aux = aux or {}
    deps = {
        nome: {
            (r.get('size'), r.get('crc'))
            for r in gs[nome].findall('rom')
        }
        for nome in ['neogeo', *aux]
    }
    for nome, g in gs.items():
        if (
            g.get('isbios') == 'yes'
            or g.get('runnable') == 'no'
            or g.find('disk') is not None
            or g.find('device_ref') is not None
            or (
                g.find('driver') is not None
                and g.find('driver').get('status')
                in ('preliminary', 'protection')
            )
        ):
            continue
        dep = g.get('romof')
        if dep and dep == g.get('cloneof') and dep in gs:
            dep = gs[dep].get('romof')
        if dep and dep not in deps:
            continue
        bios = deps.get(dep, ())
        src, opcionais = op.get(nome, (None, []))
        if src != g.get('sourcefile'):
            opcionais = []
        itens = []
        for r in g.findall('rom'):
            if (
                r.get('status') == 'nodump'
                or r.get('crc') in opcionais
                or dep
                and r.get('merge')
                and (r.get('size'), r.get('crc')) in bios
            ):
                continue
            if not r.get('crc'):
                break
            itens.append(
                [
                    r.get('name'),
                    int(r.get('size')),
                    r.get('crc'),
                    r.get('sha1'),
                ]
            )
        else:
            if itens:
                yield nome, aux.get(dep, dep), itens


def bios_fba(raiz):
    """Confere quatro membros obrigatórios do Neo Geo 2012."""
    try:
        p = filho(raiz, 'bios/neogeo.zip')
        with zipfile.ZipFile(p) as z:
            for nome, crc in (
                ('asia-s3.rom', 0x91B64BE3),
                ('sm1.sm1', 0x94416D67),
                ('sfix.sfix', 0xC2EA0CFD),
                ('000-lo.lo', 0x5A86CFF2),
            ):
                m = z.getinfo(nome)
                if m.file_size != 131072 or m.CRC != crc:
                    return False
                z.read(m)
        return True
    except FALHAS:
        return False


def fba_extra(raiz, nome, p):
    """Só inclui placas verificadas, sem ignorar BIOS de cartucho."""
    neo = nome == 'fbang.cpp'
    if neo and not bios_fba(raiz):
        return
    for tag, _, itens in fba(p.read_text('latin1')):
        if not neo or tag == 'diggerma':
            yield tag, 'neogeo' if neo else None, itens


def tabelas(raiz, refs, disponiveis, obter_dat, pais=None):
    """Mantém preferência por núcleos da imagem padrão x86_64."""
    if pais is None:
        pais = {}
    perfil = json.loads(
        filho(raiz, 'config/arcade-opcionais-44.json').read_bytes()
    )
    exigir(
        hashlib.sha256(
            json.dumps(perfil, sort_keys=True).encode()
        ).hexdigest()
        == (
            '7d3b94955d90b36205f6569724502246'
            '10aabcf25dfa84b639f66e006745f4ad'
        ),
        'tabela de opcionais divergente',
    )
    exigir(
        perfil['revisao']
        == 'a251c76229f1637e433b93e29845039752771b6d',
        'versão incompatível',
    )
    for core in [
        'fbneo',
        'mame078plus',
        'mame',
        'imame4all',
        'fbalpha',
    ]:
        pais.clear()
        if core == 'mame':
            if 'mame0289lx.zip' in refs:
                yield (
                    core,
                    atual(refs['mame0289lx.zip'], disponiveis, raiz),
                )
        elif core == 'fbalpha':
            for nome, p in refs.items():
                pais.clear()
                if nome in FBA_EXTRAS:
                    yield core, fba_extra(raiz, nome, p)
                elif nome.endswith('.cpp'):
                    texto = p.read_text('latin1')
                    pais.update(
                        re.findall(
                            r'struct BurnDriver \w+ = \{\s*'
                            r'"(\w+)",\s*"(\w+)"',
                            texto,
                        )
                    )
                    yield core, fba(texto)
        else:
            op = perfil['opcionais'] if core == 'fbneo' else {}
            import retrodata_arcade as rt

            dat = obter_dat(raiz, False, core)
            aux = (
                suportes(raiz, dat, rt)
                if core == 'mame078plus'
                else {}
            )
            pais.update(
                (g.get('name'), g.get('cloneof'))
                for g in dat.findall('game')
                if g.get('cloneof')
            )
            yield core, antigos(dat, op, aux)


def identificar(nome, proprio, lista):
    """Desempata por identificador exato entre jogos inteiros."""
    completos = [r for r in lista if r[3] <= proprio]
    if completos:
        diretos = [r for r in completos if r[0] == nome]
        if len(diretos) == 1:
            return diretos[0]
        if len(completos) == 1:
            return completos[0]
        return None
    # Uma única variante com todos os chips maiores que 256 B.
    # As tabelas pequenas ainda precisam ser obtidas e conferidas.
    tabelas = [
        r
        for r in lista
        if len(r[3] & proprio) >= 3
        and tuple(r[2][0][1:3]) in proprio
        and all(k[0] <= 256 for k in r[3] - proprio)
        and any(k[0] > 256 for k in r[3] & proprio)
    ]
    if len(tabelas) == 1:
        return tabelas[0]
    # Nunca infere a revisão de um conjunto incompleto pelo título.
    # Exige o identificador, o primeiro chip e maioria local.
    aceitos = [
        r
        for r in lista
        if r[0] == nome
        and tuple(r[2][0][1:3]) in proprio
        and len(r[3] & proprio) * 2 >= len(r[3])
    ]
    return aceitos[0] if len(aceitos) == 1 else None


def completar(precisa, tem, fontes):
    """Minimiza fontes suplementares em ordem determinística."""
    faltam = precisa - tem
    nomes = []
    while faltam and len(nomes) < 4:
        contagem = defaultdict(int)
        for k in faltam:
            for n in fontes[k]:
                contagem[n] += 1
        if not contagem:
            break
        melhor = min(contagem, key=lambda n: (-contagem[n], n))
        nomes.append(melhor)
        faltam = {k for k in faltam if melhor not in fontes[k]}
    exigir(not faltam, 'faltam chips ou fontes demais')
    return nomes


def duplicata(p, hashes, listar7):
    """Um CP2 em 7z só referencia a cópia direta se for idêntico."""
    from arcade import executavel7

    itens = listar7(p)
    exigir(
        len(itens) == 1
        and itens[0][0].lower().endswith('.cp2')
        and itens[0][1] <= 128 << 20,
        '7z sem CP2 único',
    )
    proc = subprocess.run(
        [
            executavel7(),
            'x',
            '-so',
            '-spd',
            '--',
            str(p),
        ],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        check=False,
        timeout=120,
    )
    exigir(
        not proc.returncode and len(proc.stdout) == itens[0][1],
        '7z inconsistente',
    )
    return hashes[hashlib.sha256(proc.stdout).hexdigest()]


def ler(p, rt):
    """Índice de membros sem manter os bytes após a passagem."""
    with p.open('rb') as f:
        cab = f.read(264)
    tipo = cab[:3]
    if tipo in (b'MVS', b'CP2'):
        nome = cab[4:260].split(b'\0')[0].decode('ascii')
        return nome, {rt.crc(b) for b in rt.abrir_fonte(p)}
    nome = re.sub(r'\s*\[.*', '', p.stem).lower()
    with zipfile.ZipFile(p) as z:
        return nome, {
            (m.file_size, f'{m.CRC:08x}')
            for m in z.infolist()
            if not m.is_dir()
        }


def split_integro(p, entrada, exclusivos, precisa, core):
    """Exige os chips exclusivos e recusa sobras conflitantes."""
    if not exclusivos or not exclusivos <= entrada:
        return False
    with zipfile.ZipFile(p) as z:
        pares = {
            m.filename.lower()
            for m in z.infolist()
            if (m.file_size, f'{m.CRC:08x}') in entrada & precisa
        }
        for m in z.infolist():
            if m.is_dir() or (m.file_size, f'{m.CRC:08x}') in precisa:
                continue
            nome = m.filename.lower()
            if nome.endswith(('.html', '.txt', '.nfo', '.diz')):
                continue
            # Arquivos auxiliares CPS2 não substituem os programas.
            if (
                core == 'fbalpha'
                and 'x.' in nome
                and nome.replace('x.', '.') in pares
            ):
                continue
            return False
    return True


def variantes_split(
    raiz, core, pais, completos, indice, dados, pendentes
):
    """A diferença entre o clone e o pai vem do mesmo DAT."""
    propostas = defaultdict(list)
    for tag, op in completos.items():
        pai = completos.get(pais.get(tag))
        if not pai or pai[1] != op[1]:
            continue
        unicos = op[3] - pai[3]
        if not unicos:
            continue
        for n in indice.get(max(unicos), set()) & pendentes:
            if op[3] <= dados[n] or not unicos <= dados[n]:
                continue
            try:
                p = filho(raiz, 'roms/fbneo/' + n.removeprefix('./'))
                if split_integro(p, dados[n], unicos, op[3], core):
                    propostas[n].append(op)
            except FALHAS:
                continue
    return {n: ops for n, ops in propostas.items() if len(ops) == 1}


def alternativas(
    raiz,
    refs,
    obter_dat,
    pendentes,
    nomes,
    dados,
    origens,
    neo,
    doador,
    faltas,
):
    """Tenta conjuntos diretos antes de converter bancos."""
    indice = defaultdict(set)
    por_nome = defaultdict(set)
    for n in pendentes:
        por_nome[nomes[n]].add(n)
        for k in dados[n]:
            if k[0] >= 1024:
                indice[k].add(n)
    disponiveis = set(origens)
    proximos = defaultdict(list)
    pais = {}
    for core, jogos in tabelas(
        raiz, refs, disponiveis, obter_dat, pais
    ):
        completos = {}
        candidatos = defaultdict(list)
        for tag, dep, itens in jogos:
            usa_bios = core in ('fbneo', 'fbalpha')
            if (
                not re.fullmatch('[a-z0-9_+-]{1,64}', tag)
                or dep == 'neogeo'
                and not (neo if usa_bios else doador)
            ):
                continue
            precisa = {tuple(r[1:3]) for r in itens}
            if len(precisa) < 2:
                continue
            ausentes = precisa - disponiveis
            chave = tuple(itens[0][1:3])
            opcao = (tag, dep, itens, precisa)
            if not ausentes and pais:
                completos[tag] = opcao
            # DATs antigos podem ordenar por nome e começar pela PROM.
            # Só completar por essa via com o identificador exato e
            # todos os chips maiores presentes na própria origem.
            for n in por_nome.get(tag, ()):
                if n not in pendentes:
                    continue
                fora = precisa - dados[n]
                if ausentes and len(precisa & dados[n]) >= 2:
                    faltas.setdefault(n, []).append(
                        (
                            len(ausentes),
                            core,
                            tag,
                            [
                                r[0]
                                for r in itens
                                if tuple(r[1:3]) in ausentes
                            ],
                        )
                    )
                if (
                    not ausentes
                    and chave not in dados[n]
                    and len(precisa & dados[n]) >= 3
                    and all(k[0] <= 256 for k in fora)
                ):
                    candidatos[n].append(opcao)
            # Indexar por qualquer chip grande evita supor que o
            # primeiro seja o programa, inclusive em DATs alfabéticos.
            vistos = set()
            for k in precisa:
                vistos.update(indice.get(k, ()))
            for n in vistos & pendentes:
                proprio = dados[n]
                if (
                    not ausentes
                    and chave in proprio
                    and (
                        nomes[n] == tag
                        or all(k[0] <= 256 for k in precisa - proprio)
                    )
                ):
                    candidatos[n].append(opcao)
                else:
                    comuns = len(precisa & proprio)
                    if (
                        comuns >= 2
                        and comuns * 2 >= len(precisa)
                        and precisa - proprio
                    ):
                        proximos[n].append((core, opcao))
        yield core, candidatos, {}, False
        splits = variantes_split(
            raiz, core, pais, completos, indice, dados, pendentes
        )
        yield core, splits, {}, True
    # A conversão nunca empresta dados de outra revisão. O mesmo
    # algoritmo do alvo confere chips antes de propor uma montagem.
    import retrodata_arcade as rt

    for n in sorted(pendentes & proximos.keys()):
        ops = proximos[n]
        tamanhos = {k[0] for k in dados[n]}
        ops = [
            (c, op)
            for c, op in ops
            if all(
                t in tamanhos or t * 2 in tamanhos
                for t, _ in op[3] - dados[n]
            )
        ]
        if not ops:
            continue
        falta = set().union(*(op[3] for _, op in ops)) - dados[n]
        try:
            p = filho(raiz, 'roms/fbneo/' + n.removeprefix('./'))
            ampliado = dados[n] | {
                rt.crc(b) for b in rt.ajustados(p, falta)
            }
        except FALHAS:
            continue
        integrais = defaultdict(list)
        for core, op in ops:
            if op[3] <= ampliado:
                integrais[core].append(op)
        for core, lista in integrais.items():
            if n in pendentes:
                yield core, {n: lista}, {n: ampliado}, False


def limpar_temporario(pasta):
    """Tolera atraso de exclusão no Windows e no WSL sobre exFAT."""
    try:
        pasta.cleanup()
        return
    except OSError as erro:
        if erro.errno != errno.ENOTEMPTY and getattr(
            erro, 'winerror', None
        ) not in (5, 145):
            raise
    # A limpeza normal já removeu os arquivos. Nunca apague uma
    # entrada nova durante as tentativas de remover diretórios vazios.
    p = Path(pasta.name)
    for espera in (0.1, 0.3, 0.6, 1.5, 2.5, 4):
        time.sleep(espera)
        try:
            if p.is_symlink():
                raise ValueError('temporário substituído')
            for q in reversed(list(p.rglob('*'))):
                if q.is_dir() and not q.is_symlink():
                    q.rmdir()
            p.rmdir()
            return
        except OSError:
            if not p.exists():
                return
    raise OSError('temporário ainda ocupado', str(p))


@contextmanager
def temporario(raiz):
    pasta = tempfile.TemporaryDirectory(dir=raiz / '.retrodata-local')
    try:
        yield Path(pasta.name)
    finally:
        limpar_temporario(pasta)


def filtrar_cp2(p, tag, opcoes):
    """O ZIP pai não autoriza trocar a edição declarada."""
    with p.open('rb') as f:
        cab = f.read(264)
        if cab[:4] != b'CP2\0':
            return opcoes
        f.seek(int.from_bytes(cab[260:], 'little'), 1)
        pai = f.read(256).split(b'\0', 1)[0]
    if pai in (b'', b'cache', b'rominfo'):
        return opcoes
    return [op for op in opcoes if op[0] == tag]


def recuperar(
    raiz,
    rel,
    mapa,
    neo,
    doador,
    refs,
    obter_dat,
    listar7,
    *,
    somente_saldo=False,
):
    """Ensaia a montagem dos candidatos com a rotina do alvo."""
    import retrodata_arcade as rt

    pasta = filho(raiz, 'roms/fbneo')
    dados, hashes, alias, nomes, pendentes = {}, {}, {}, {}, set()
    origens = defaultdict(set)
    for n, v in sorted(rel.items()):
        try:
            p = filho(pasta, n)
            if p.suffix.lower() == '.7z' or 'CRC inválido' in str(v):
                continue
            nomes[n], dados[n] = ler(p, rt)
            if isinstance(v, str) or (
                not somente_saldo and v[0] == 'imame4all'
            ):
                pendentes.add(n)
            if v == 'formato CP2':
                hashes[digest(p)] = n
            for k in dados[n]:
                origens[k].add(n)
        except FALHAS as erro:
            if isinstance(v, str):
                rel[n] = 'revisar fonte: ' + str(erro)
    for n in sorted(rel):
        if n.endswith('.7z') and isinstance(rel[n], str):
            try:
                alias[n] = duplicata(filho(pasta, n), hashes, listar7)
            except FALHAS:
                rel[n] = 'CP2 interno sem cópia direta verificada'
    emitidas = {}
    fontes_sha = {}
    faltas = {}
    for core, candidatos, conversoes, split in alternativas(
        raiz,
        refs,
        obter_dat,
        pendentes,
        nomes,
        dados,
        origens,
        neo,
        doador,
        faltas,
    ):
        for n, ops in sorted(candidatos.items()):
            if core not in PADRAO and not isinstance(rel[n], str):
                continue
            ops = filtrar_cp2(filho(pasta, n), nomes[n], ops)
            if not ops:
                continue
            proprio = conversoes.get(n, dados[n])
            selecionado = (
                ops[0]
                if split
                else identificar(nomes[n], proprio, ops)
            )
            if not selecionado and len(ops) == 1:
                op = ops[0]
                if (
                    op[0] == nomes[n]
                    and len(op[3] & proprio) >= 3
                    and all(k[0] <= 256 for k in op[3] - proprio)
                ):
                    selecionado = op
            if not selecionado:
                continue
            tag, dep, itens, precisa = selecionado
            try:
                principal = filho(pasta, n)
                outros = completar(precisa, proprio, origens)
                fontes = []
                for caminho in [n, *outros]:
                    arq = filho(pasta, caminho)
                    if caminho not in fontes_sha:
                        fontes_sha[caminho] = digest(arq)
                    fontes.append(
                        [
                            arq.name if caminho != n else '',
                            fontes_sha[caminho],
                        ]
                    )
                receita = [core, tag, fontes, itens]
                with temporario(raiz) as t:
                    rt.montar(
                        pasta,
                        principal,
                        receita[2:],
                        Path(t) / (tag + '.zip'),
                    )
                chave = fontes[0][1]
                rota = [core, tag, 'zip', dep]
                pre = mapa.get(chave, [])
                exigir(
                    chave not in emitidas
                    or emitidas[chave] == receita,
                    'colisão',
                )
                mapa[chave] = [rota] + [r for r in pre if r != rota]
                emitidas[chave] = receita
                rel[n] = rota + ['montagem']
                pendentes.remove(n)
            except FALHAS as erro:
                faltas.setdefault(n, []).append(
                    (0, core, tag, [str(erro)])
                )
    for n in pendentes:
        if not isinstance(rel[n], str):
            continue
        if faltas.get(n):
            _, core, tag, lista = min(faltas[n])
            rel[n] = f'{core}/{tag}: conferir ' + ', '.join(lista)
        elif rel[n].startswith('formato'):
            rel[n] += ' sem composição comprovada'
    for n, alvo in alias.items():
        p = filho(pasta, n)
        if not isinstance(rel[alvo], str):
            chave = fontes_sha[alvo]
            outra = digest(p)
            mapa[outra] = mapa[chave]
            c, t, fontes, itens = emitidas[chave]
            emitidas[outra] = [
                c,
                t,
                [[Path(alvo).name, chave], *fontes[1:]],
                itens,
            ]
            rel[n] = rel[alvo][:4] + ['alias']
        else:
            rel[n] = 'CP2 idêntico a ' + alvo + ' · ' + rel[alvo]
    return emitidas

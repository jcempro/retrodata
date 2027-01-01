# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia.
"""FT-002. Conferência, exportação e recuperação incremental."""

import argparse
import csv
import hashlib
import io
import json
import re
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import arcade
import recompor
from catalogo import Catalogo, exigir, filho
from midias import digest

BASE = (
    '05366b6736aaaf564c44fe41b7492d6ed9ad35348873d544de0d814461349c8e'
)
LOCAL = '.retrodata-local/'
ES = 'system/configs/emulationstation/'
PASTA = 'roms/fbneo/'
PADRAO = {'fbneo', 'mame078plus', 'mame'}


def carregar(raiz):
    """Exige a fotografia anterior e a mesma população do catálogo."""
    b = filho(raiz, LOCAL + 'base-504.json').read_bytes()
    exigir(hashlib.sha256(b).hexdigest() == BASE, 'base alterada')
    inicial = json.loads(b)
    atual = json.loads(
        filho(raiz, LOCAL + 'rotas-44.json').read_bytes()
    )
    cat = Catalogo(filho(raiz, PASTA + 'gamelist.xml').read_bytes())
    nomes = {j['path'] for j in cat.games}
    exigir(
        len(cat.games) == len(nomes) == 1238
        and nomes == inicial.keys() == atual.keys(),
        'catálogo divergente',
    )
    return inicial, atual


def pistas(raiz, pendentes):
    """Indícios por nome curto não entram no cálculo das rotas."""
    fichas = {}
    refs = recompor.referencias(raiz, False, None)
    for g in recompor.maquinas(refs['mame0289lx.zip']):
        tag = g.get('name')
        if tag not in pendentes:
            continue
        discos = {
            d.get('name') + '.chd'
            for d in g.findall('disk')
            if d.get('name') and d.get('optional') != 'yes'
        }
        if discos:
            fichas[tag] = 'MAME 0.289 exige disco ' + ', '.join(
                sorted(discos)
            )
        elif g.get('romof'):
            fichas[tag] = 'MAME 0.289 referencia ' + g.get('romof')
    for g in arcade.obter_dat(raiz, False, 'mame078plus').findall(
        'game'
    ):
        tag = g.get('name')
        driver = g.find('driver')
        if (
            tag in pendentes
            and driver is not None
            and driver.get('status') in ('preliminary', 'protection')
        ):
            fichas[tag] = (
                fichas.get(tag, '')
                + ' / MAME 2003 Plus com driver '
                + driver.get('status')
            ).lstrip(' /')
    return fichas


def comparar(raiz, pendentes):
    """Indica diferenças sem escolher clones para jogar."""
    indice = defaultdict(set)
    presenca = {}
    for n in pendentes:
        p = filho(raiz, PASTA + n.removeprefix('./'))
        if not zipfile.is_zipfile(p):
            continue
        try:
            with zipfile.ZipFile(p) as z:
                presenca[n] = {
                    (m.file_size, f'{m.CRC:08x}')
                    for m in z.infolist()
                    if not m.is_dir()
                }
        except zipfile.BadZipFile:
            continue
        for k in presenca[n]:
            if k[0] >= 1024:
                indice[k].add(n)
    proximos = defaultdict(list)
    for core in ('fbneo', 'mame078plus', 'imame4all'):
        dat = arcade.obter_dat(raiz, False, core)
        for g in dat.findall('game'):
            itens = {
                (int(r.get('size')), r.get('crc')): r.get('name')
                for r in g.findall('rom')
                if r.get('size') and r.get('crc')
            }
            contagem = Counter(
                n for k in itens for n in indice.get(k, ())
            )
            for n, coincidem in contagem.items():
                if coincidem < 2:
                    continue
                faltam = sorted(
                    itens[k] for k in itens.keys() - presenca[n]
                )
                proximos[n].append(
                    (
                        len(faltam),
                        -coincidem,
                        core,
                        g.get('name'),
                        faltam,
                    )
                )
    notas = {}
    for n, ops in proximos.items():
        falta, _, core, tag, itens = min(ops)
        exemplo = ', '.join(itens[:5])
        notas[n] = f'{core}/{tag} · {falta} fora do ZIP'
        if exemplo:
            notas[n] += ' · ' + exemplo
    return notas


def campo(s):
    """Protege campos para abertura como planilha."""
    s = str(s)
    return (
        "'" + s if s.lstrip().startswith(('=', '+', '-', '@')) else s
    )


def grupo(v):
    if isinstance(v, str):
        return 'Pendente'
    return 'Padrão' if v[0] in PADRAO else 'Condicional'


def csv_saldo(raiz, inicial, atual):
    """Exporta 504 linhas em ordem estável com os aliases."""
    buf = io.StringIO(newline='')
    w = csv.writer(buf, delimiter=';', lineterminator='\r\n')
    w.writerow(
        [
            'Arquivo',
            'Grupo',
            'Núcleo',
            'Conjunto',
            'Método',
            'Dependência',
            'Diagnóstico',
            'Indício por nome, sem validar identidade',
            'Comparação de chips, sem validar variante',
            'Próximo teste',
        ]
    )
    tags = {
        n: re.sub(r'\s*\[.*', '', Path(n).stem).lower()
        for n, v in inicial.items()
        if isinstance(v, str)
    }
    outros = pistas(
        raiz, {tags[n] for n in tags if isinstance(atual[n], str)}
    )
    pistas_zip = comparar(
        raiz,
        [
            n
            for n in tags
            if isinstance(atual[n], str)
            and 'CRC inválido' not in atual[n]
        ],
    )
    for n, tag in sorted(tags.items()):
        v = atual[n]
        c = t = met = dep = erro = pista = ''
        if isinstance(v, str):
            erro = v
            pista = outros.get(tag, '')
            passo = 'Conferir componentes e versão no DAT'
            if 'CRC inválido' in v:
                passo = 'Recuperar cópia íntegra de ax3004m01.mrom4'
            elif 'exige disco' in pista:
                passo = 'Conferir também o CHD e seu SHA-1'
        else:
            c, t, _, dep, met = v
            dep = dep[1] if isinstance(dep, list) else dep or ''
            passo = 'Verificar no aparelho e testar a partida'
            if c not in PADRAO:
                passo = (
                    'Requer núcleo adicional compatível e seu .info'
                )
        w.writerow(
            map(
                campo,
                [
                    n,
                    grupo(v),
                    c,
                    t,
                    met,
                    dep,
                    erro,
                    pista,
                    pistas_zip.get(n, ''),
                    passo,
                ],
            )
        )
    return buf.getvalue().encode('utf-8-sig')


def validar(raiz, inicial, atual, *, candidato=None):
    """Confere pacote, fontes, catálogo, relatório e hashes."""
    p = filho(raiz, LOCAL + 'retrodata44.pyz')
    # O instalador também contém Windows, diagnóstico e inventário.
    # Reproduzir o pacote cobre adições, omissões e conteúdo alterado.
    bruto = p.read_bytes() if candidato is None else candidato
    if candidato is None:
        exigir(bruto == arcade.pacote(raiz), 'pacote divergente')
    with zipfile.ZipFile(io.BytesIO(bruto)) as z:
        m = json.loads(z.read(ES + 'arcade-44.json'))
    exigir(m['versao'] == 44, 'versão incorreta')
    rotas = m['rotas']
    receitas = m['receitas']
    vistos = set()
    fontes = {}

    def ler(nome):
        if nome not in fontes:
            fontes[nome] = digest(filho(raiz, nome))
        return fontes[nome]

    for n, v in atual.items():
        antes = inicial[n]
        if isinstance(v, str):
            exigir(isinstance(antes, str), n)
            continue
        chave = ler(PASTA + Path(n).name)
        vistos.add(chave)
        exigir(rotas[chave][0] == v[:4], n)
        if isinstance(antes, list):
            exigir(antes[:4] in rotas[chave], n)
        if v[4] not in ('montagem', 'alias'):
            continue
        core, tag, origens, itens = receitas[chave]
        exigir([core, tag] == v[:2] and itens and origens, n)
        exigir(bool(origens[0][0]) == (v[4] == 'alias'), n)
        for arq, sha in origens:
            exigir(ler(PASTA + (arq or Path(n).name)) == sha, n)
        if v[4] == 'alias':
            base = receitas[origens[0][1]]
            exigir(base[:2] == [core, tag] and base[3] == itens, n)
        exigir(len({i[0].casefold() for i in itens}) == len(itens), n)
        exigir(
            all(
                i[1] > 0 and re.fullmatch('[0-9a-f]{8}', i[2])
                for i in itens
            ),
            n,
        )
    exigir(
        vistos == rotas.keys() and receitas.keys() <= vistos, 'órfãos'
    )
    for ops in rotas.values():
        for core, tag, ext, dep in ops:
            exigir(
                core in PADRAO | {'imame4all', 'fbalpha'}
                and re.fullmatch('[a-z0-9_+-]{1,64}', tag)
                and ext in ('zip', '7z'),
                tag,
            )
            if isinstance(dep, list):
                lugar = 'bios/' if dep[0] == 'qsound_hle' else PASTA
                exigir(ler(lugar + dep[1]) == dep[2], tag)
            elif dep == 'neogeo':
                if core in ('fbneo', 'fbalpha'):
                    exigir(ler('bios/neogeo.zip') == m['neogeo'], tag)
                else:
                    exigir(
                        ler(PASTA + m['legado'][0]) == m['legado'][1],
                        tag,
                    )
    print(
        'Pacote e fontes verificados',
        hashlib.sha256(bruto).hexdigest(),
        len(vistos),
        'chaves,',
        len(receitas),
        'receitas,',
        len(fontes),
        'fontes',
    )


def incorporar(raiz, mapa, anterior, propostas, rotas, receitas):
    """Preserva todas as opções e receitas anteriores."""
    import automatizar

    antes = {
        k: v.copy()
        for k, v in mapa.items()
        if k in ('rotas', 'receitas')
    }
    resultado = anterior.copy()
    for n, v in propostas.items():
        if not isinstance(anterior[n], str):
            continue
        if isinstance(v, list):
            chave = digest(filho(raiz, PASTA + Path(n).name))
            exigir(chave not in antes['rotas'], 'origem já associada')
            exigir(
                rotas[chave][0] == v[:4]
                and receitas[chave][:2] == v[:2],
                'proposta divergente',
            )
            mapa['rotas'][chave] = rotas[chave]
            mapa['receitas'][chave] = receitas[chave]
        resultado[n] = v
    automatizar.cobertura(antes, mapa)
    return resultado


def regularizar(raiz, inicial, atual):
    """Reavalia o saldo sem descartar o mapa aprovado."""
    import automatizar as au

    with au.trava(raiz):
        marca = au.marcas(raiz)
        csv_local = LOCAL + 'arcade-504.csv'
        originais = {
            nome: au.ler(filho(raiz, nome))
            for nome in (au.MAPA, au.REL, au.PYZ, csv_local)
        }
        exigir(json.loads(originais[au.REL]) == atual, 'saldo mudou')
        mapa = json.loads(originais[au.MAPA])
        propostas, rotas = atual.copy(), {}
        refs = recompor.referencias(raiz, False, arcade.salvar)
        receitas = recompor.recuperar(
            raiz,
            propostas,
            rotas,
            mapa['neogeo'],
            mapa['legado'],
            refs,
            arcade.obter_dat,
            arcade.listar7,
            somente_saldo=True,
        )
        novo = incorporar(
            raiz, mapa, atual, propostas, rotas, receitas
        )
        bruto = arcade.serializar(mapa)
        pacote = arcade.pacote(raiz, mapa=bruto)
        validar(raiz, inicial, novo, candidato=pacote)
        novos = {
            au.MAPA: bruto,
            au.REL: arcade.serializar(novo),
            au.PYZ: pacote,
            csv_local: csv_saldo(raiz, inicial, novo),
        }
        exigir(au.marcas(raiz) == marca, 'acervo mudou')
        au.publicar(raiz, novos, originais)
        return novo


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    modo = cli.add_mutually_exclusive_group()
    modo.add_argument('--exportar', action='store_true')
    modo.add_argument(
        '--regularizar',
        action='store_true',
        help='incorporar apenas novas montagens provadas',
    )
    args = cli.parse_args()
    raiz = arcade.RAIZ
    foto = filho(raiz, LOCAL + 'base-504.json')
    if args.exportar and not foto.exists():
        dados = arcade.rotas(raiz)
        b = (
            json.dumps(
                dados, ensure_ascii=False, sort_keys=True, indent=1
            )
            + '\n'
        ).encode()
        exigir(
            hashlib.sha256(b).hexdigest() == BASE,
            'base não reproduzida',
        )
        arcade.salvar(foto, b, None)
    inicial, atual = carregar(raiz)
    if args.regularizar:
        novo = regularizar(raiz, inicial, atual)
        print(dict(Counter(map(grupo, novo.values()))))
        return
    saldo = csv_saldo(raiz, inicial, atual)
    p = filho(raiz, LOCAL + 'arcade-504.csv')
    if args.exportar:
        antes = p.read_bytes() if p.exists() else None
        if antes != saldo:
            arcade.salvar(p, saldo, antes)
    else:
        exigir(p.read_bytes() == saldo, 'saldo divergente')
        validar(raiz, inicial, atual)
    for tipo in (str, list):
        linhas = [
            v
            for n, v in atual.items()
            if isinstance(inicial[n], tipo)
        ]
        print(len(linhas), dict(Counter(map(grupo, linhas))))


if __name__ == '__main__':
    main()

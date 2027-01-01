# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia.
"""Coleções locais do Batocera por gênero e participantes."""

import argparse
import csv
import hashlib
import io
import json
import re
import sys
import tempfile
import unicodedata
from collections import defaultdict
from pathlib import Path

from acervo import transacao
from arcade import salvar
from automatizar import trava
from catalogo import Catalogo, exigir, filho
from midias import digest

ROOT = Path(__file__).resolve().parents[1]
ES = 'system/configs/emulationstation/'
PASTA = ES + 'collections/'
ESTADO = 'retrodata.json'
MODOS = ('coop', 'versus')
ALIAS = {
    'briga-de-rua': 'beat-em-up',
    'beat-em-up': 'beat-em-up',
    'beatem-up': 'beat-em-up',
    'beat-em-ups': 'beat-em-up',
    'brawler': 'beat-em-up',
    'belt-scroller': 'beat-em-up',
    'action': 'acao',
    'adventure': 'aventura',
    'jogos-de-rpg': 'rpg',
    'rpg-de-acao': 'rpg',
    'reflexao': 'quebra-cabecas',
    'horizontal': 'shoot-em-up',
    'vertical': 'shoot-em-up',
    'diagonal': 'shoot-em-up',
    'pilotagem': 'corrida',
    'tiro-com-lightgun': 'tiro',
    'esporte-com-animais': 'esporte',
    'jogo-de-tabuleiro-asiatico': 'jogo-de-tabuleiro',
}
NOME = r'custom-[a-z0-9]+(?:-[a-z0-9]+)*\.cfg'


def slug(s):
    texto = unicodedata.normalize('NFKD', s.casefold())
    texto = ''.join(c for c in texto if not unicodedata.combining(c))
    return re.sub('[^a-z0-9]+', '-', texto).strip('-')


def generos(texto):
    saida = set()
    for trecho in re.split('[,;|]', texto):
        termo = slug(trecho.split('/')[0])
        if termo.startswith('corrida-'):
            termo = 'corrida'
        if termo:
            saida.add(ALIAS.get(termo, termo))
        if re.search(
            r'\b(beat-?em-up|briga-de-rua|brawler)\b', slug(trecho)
        ):
            saida.add('beat-em-up')
    return saida


def quantidades(lista):
    exigir(
        isinstance(lista, list)
        and all(type(n) is int and 2 <= n <= 64 for n in lista)
        and len(set(lista)) == len(lista),
        'quantidade inválida',
    )
    return sorted(lista)


def analisar(j, regra, romset, cfg, np):
    """Uma faixa genérica de jogadores nunca cria um modo."""
    exigir(
        not regra or regra['id'] == j['@id'], 'ID mudou: ' + j['path']
    )
    grupos = set(regra.get('generos', generos(j.get('genre', ''))))
    exigir(
        all(
            re.fullmatch('[a-z0-9]+(?:-[a-z0-9]+)*', g)
            for g in grupos
        ),
        'gênero inválido',
    )
    origem = [
        'curadoria de gênero' if 'generos' in regra else 'genre'
    ]
    avisos = []
    if not grupos:
        avisos.append('gênero pendente')
        grupos.add('a-classificar')
    dados = np.get(romset, '')
    if not dados and j.get('@sistema') == 'fbneo':
        # Um nome exato só sinaliza alternância, nunca cria um modo.
        nome = j['name'].lower()
        stem = re.sub(r' \[\d+\]$', '', Path(j['path']).stem.lower())
        if nome == stem and np.get(nome) in (
            '1P',
            '2P alt',
            '4P alt',
            '6P alt',
            '8P alt',
        ):
            dados = np[nome]
            origem.append(f'indício nominal {nome}')
            romset = nome
    if not dados and 'referencia_alternada' in regra:
        romset = regra['referencia_alternada']
        dados = np[romset]
        exigir(
            dados.endswith(' alt'),
            'referência de alternância inválida',
        )
        origem.append('indício por jogo de referência')
    if regra.get('alternado') is True:
        exigir(not dados, 'alternância conflitante')
        origem.append('vezes alternadas por edição')
        dados = 'alt'
    sim = re.search(r'(\d+)P sim', dados)
    jogadores = j.get('players', '')
    faixa = re.fullmatch(r'(?:1-)?([1-9][0-9]?)', jogadores)
    teto = int(faixa[1]) if faixa else None
    if dados and dados != 'alt':
        origem.append(f'NPlayers {romset} {dados}')
        if sim and teto and int(sim[1]) != teto:
            avisos.append('limite simultâneo diferente de players')
    modos = {}
    if regra.get('individual') is True:
        exigir(not any(m in regra for m in MODOS), 'modo conflitante')
        origem.append('individual por edição')
    elif 'modos_sem_limite' in regra:
        exigir(
            not any(m in regra for m in MODOS), 'limites conflitantes'
        )
        for m in regra['modos_sem_limite']:
            exigir(m in MODOS and m not in regra, 'modo inválido')
            modos[m] = []
        origem.append(regra['fonte'])
    elif any(m in regra for m in MODOS):
        exigir(
            all(m in regra for m in MODOS), 'informe ambos os modos'
        )
        modos = {m: quantidades(regra[m]) for m in MODOS if regra[m]}
        origem.append(regra.get('fonte', 'curadoria por edição'))
    elif dados == '1P' or ('alt' in dados and not sim):
        if 'multijogador' in slug(j.get('mode', '')):
            avisos.append('modo divergente de NPlayers')
    else:
        modo = slug(j.get('mode', ''))
        duelo = 'versus' in slug(j.get('genre', '')).split('-')
        limite = int(sim[1]) if sim else teto
        revisados = [m for m in MODOS if romset and romset in cfg[m]]
        if revisados and sim:
            origem.append('modo por variante')
            for m in revisados:
                modos[m] = list(range(2, limite + 1))
        elif duelo or modo == 'multijogador-competitivo':
            origem.append('genre versus' if duelo else 'mode')
            modos['versus'] = [2] if limite == 2 else []
        elif modo == 'multijogador-cooperativo':
            origem.append('mode')
            modos['coop'] = [2] if limite == 2 else []
        if modo == 'multijogador-cooperativo' and 'coop' not in modos:
            avisos.append(
                'coop do XML em conflito com variante ou gênero'
            )
    if (
        not modos
        and not dados.endswith('alt')
        and dados != '1P'
        and (teto != 1 or sim)
        and regra.get('individual') is not True
    ):
        avisos.append('modo local a confirmar')
    if any(not nums for nums in modos.values()):
        avisos.append('quantidade por modo a confirmar')
    return (
        sorted(grupos),
        modos,
        origem,
        avisos,
        dados.endswith('alt') and not modos,
    )


def carregar(raiz):
    leituras = {}

    def ler(rel):
        p = filho(raiz, rel)
        leituras[p] = p.read_bytes()
        return leituras[p]

    cfg = json.loads(ler('config/colecoes.json'))
    exigir(cfg['versao'] == 1, 'configuração incompatível')
    np = json.loads(ler('config/jogadores-arcade.json'))['jogadores']
    rotas = json.loads(ler(ES + 'arcade-44.json'))['rotas']
    listas = defaultdict(set)
    linhas = []
    caminhos = set()
    caixas = {}
    for xml in sorted(filho(raiz, 'roms').glob('*/gamelist.xml')):
        s = xml.parent.name
        cat = Catalogo(ler(f'roms/{s}/gamelist.xml'))
        jogos = list(cat.games)
        avulsos = {}
        nomes = {Path(j['path']).stem.casefold() for j in jogos}
        for chave, extra in cfg.get('avulsos', {}).items():
            if (
                chave.split('/')[0] != s
                or Path(chave).stem.casefold() in nomes
            ):
                continue
            exigir(
                s == 'snes' and chave.endswith('.smc'),
                'avulso incompatível',
            )
            alvo = filho(raiz, 'roms/' + chave)
            if not alvo.is_file():
                continue
            exigir(
                digest(alvo) == extra['sha256'],
                'avulso divergente: ' + chave,
            )
            avulsos[chave] = extra
            jogos.append(
                {
                    'path': './' + chave.split('/', 1)[1],
                    'name': extra['nome'],
                    '@id': '',
                }
            )
        for j in jogos:
            caminho = s + '/' + j['path'].removeprefix('./')
            exigir(not any(ord(c) < 32 for c in caminho), caminho)
            p = filho(raiz, 'roms/' + caminho)
            for parte in p.relative_to(raiz).parts[::-1]:
                pai = p.parent
                if pai not in caixas:
                    caixas[pai] = {x.name for x in pai.iterdir()}
                exigir(
                    parte in caixas[pai],
                    'caixa divergente: ' + caminho,
                )
                p = pai
            p = raiz / 'roms' / caminho
            chave = unicodedata.normalize('NFC', caminho).casefold()
            exigir(p.is_file() and chave not in caminhos, caminho)
            caminhos.add(chave)
            variante = ''
            if s == 'fbneo':
                rotas_jogo = rotas.get(digest(p))
                if rotas_jogo:
                    variante = rotas_jogo[0][1]
            j['@sistema'] = s
            regra = avulsos.get(caminho) or cfg['edicoes'].get(
                caminho, {}
            )
            gs, ms, fontes, obs, alternado = analisar(
                j, regra, variante, cfg, np
            )
            if caminho in avulsos:
                fontes.extend(
                    ['arquivo avulso por SHA-256', regra['fonte']]
                )
                obs.append(
                    'fora do XML, exige detecção de jogos pelo menu'
                )
            rom = '/userdata/roms/' + caminho
            for g in gs:
                listas['genero-' + g].add(rom)
            for m, nums in ms.items():
                listas[m].add(rom)
                for n in nums:
                    listas[f'{m}-{n}x'].add(rom)
            if alternado:
                listas['jogadores-alternados'].add(rom)
            if all(m in ms for m in MODOS):
                listas['coop-e-versus'].add(rom)
            titulo = j['name']
            if titulo.lstrip().startswith(('=', '+', '-', '@')):
                titulo = "'" + titulo
            linhas.append(
                [
                    caminho,
                    titulo,
                    ', '.join(gs),
                    *[
                        ', '.join(str(n) + 'x' for n in ms[m])
                        or 'sim'
                        if m in ms
                        else ''
                        for m in MODOS
                    ],
                    j.get('players', ''),
                    variante,
                    ' | '.join(fontes),
                    ' | '.join(obs),
                ]
            )
    exigir(linhas, 'nenhum catálogo')
    return listas, linhas, leituras


def montar(raiz, listas):
    """Recusa sobrescrever uma edição manual ou lista alheia."""
    estado = filho(raiz, PASTA + ESTADO)
    antes = estado.read_bytes() if estado.exists() else None
    antigos = json.loads(antes) if antes is not None else {}
    novos = {'custom-' + k + '.cfg': v for k, v in listas.items()}
    plano = []
    atlas = {}
    for nome in sorted(set(antigos) | set(novos)):
        exigir(re.fullmatch(NOME, nome), nome)
        p = filho(raiz, PASTA + nome)
        b = p.read_bytes() if p.exists() else None
        if nome in antigos:
            exigir(
                b is not None
                and hashlib.sha256(b).hexdigest() == antigos[nome],
                'coleção editada ou ausente: ' + nome,
            )
        else:
            exigir(not b or not b.strip(), 'coleção manual: ' + nome)
        dados = ''.join(
            x + '\n' for x in sorted(novos.get(nome, ()))
        ).encode()
        atlas[nome] = hashlib.sha256(dados).hexdigest()
        if dados != b:
            plano.append((p, b, dados))
    doc = (
        json.dumps(atlas, sort_keys=True, indent=2) + '\n'
    ).encode()
    if doc != antes:
        plano.append((estado, antes, doc))
    return plano


def publicar(raiz, plano, leituras):
    base = filho(raiz, '.retrodata-local/entrada')
    base.mkdir(exist_ok=True, parents=True)
    filho(raiz, PASTA.rstrip('/')).mkdir(exist_ok=True, parents=True)
    textos = []
    novos = []
    with tempfile.TemporaryDirectory(
        dir=base, prefix='colecoes-'
    ) as tmp:
        for p, antes, dados in plano:
            if antes is None:
                src = Path(tmp) / p.name
                src.write_bytes(dados)
                novos.append(
                    (src, p, hashlib.sha256(dados).hexdigest())
                )
            else:
                textos.append((p, antes, dados))
        for p, b in leituras.items():
            exigir(p.read_bytes() == b, 'fonte alterada: ' + p.name)
        return transacao(raiz, textos, novos, [], [])


def executar(raiz, aplicar=False):
    with trava(raiz):
        listas, linhas, leituras = carregar(raiz)
        plano = montar(raiz, listas)
        saida = io.StringIO()
        csv.writer(saida, delimiter=';').writerows(
            [
                [
                    'Jogo',
                    'Título',
                    'Gênero',
                    'Coop',
                    'Versus',
                    'Players XML',
                    'Variante',
                    'Base',
                    'Observações',
                ],
                *linhas,
            ]
        )
        p = filho(raiz, '.retrodata-local/colecoes.csv')
        b = p.read_bytes() if p.exists() else None
        dados = saida.getvalue().encode('utf-8-sig')
        if dados != b:
            salvar(p, dados, b)
        print(
            'Aplicação' if aplicar else 'Simulação',
            len(linhas),
            'jogos,',
            len(listas),
            'listas,',
            len(plano),
            'arquivos a gravar',
        )
        for k, v in sorted(listas.items()):
            print(k, len(v))
        print(
            'Nos dois modos',
            len(
                listas.get('coop', set())
                & listas.get('versus', set())
            ),
        )
        print('Relatório', p)
        if aplicar and plano:
            return publicar(raiz, plano, leituras)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--aplicar', action='store_true')
    try:
        executar(ROOT, cli.parse_args().aplicar)
    except (
        OSError,
        KeyError,
        TypeError,
        ValueError,
        RuntimeError,
    ) as e:
        sys.exit('Coleções interrompidas. ' + str(e))

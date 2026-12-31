# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso sob licença, sem garantia.
"""Leitura fiel de gameList, conciliação de datas e derivados do retrodata."""
import csv
import datetime as dt
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path
from xml.parsers import expat
from xml.sax.saxutils import escape


def exigir(ok, erro):
    """Interrompe o lote mesmo sob python -O."""
    if not ok:
        raise ValueError(erro)


def filho(raiz, relativo):
    """Rejeita travessia, alias de unidade, link e outra raiz Git."""
    partes = relativo.removeprefix('./').split('/')
    p = raiz
    for nome in partes:
        exigir(nome not in ('', '.', '..') and not re.search(r'[:\\\x00]', nome)
               and nome.casefold() != '.git' and nome == nome.rstrip('. '), relativo)
        p = p / nome
        exigir(not p.is_symlink() and not p.is_junction(), f'link: {p}')
        if p.is_dir():
            exigir(not (p / '.git').exists() and not p.is_mount(), f'fronteira: {p}')
    if p.is_file():
        exigir(p.stat().st_nlink <= 1, f'link físico: {p}')
    return p


class Catalogo:
    """Indexa campos simples por posição UTF-8 sem reserializar o documento."""

    def __init__(self, bruto):
        """Lê apenas game e folder diretos. Rejeita DTD e campos ambíguos."""
        self.bruto = bruto
        bruto.decode('utf-8-sig')
        self.jogos, self.campos, pilha = [], [], []
        self.mudancas = {}
        parser = expat.ParserCreate('UTF-8')

        def inicio(tag, attrs):
            """Registra posições de bytes, inclusive com BOM e caracteres multibyte."""
            if not pilha:
                exigir(tag == 'gameList', 'raiz XML inválida')
            if len(pilha) == 1 and tag in ('game', 'folder'):
                self.jogos.append({'@tipo': tag, '@id': attrs.get('id', '')})
            pilha.append((tag, parser.CurrentByteIndex))

        def fim(tag):
            """Retém as bordas de texto simples e ignora estruturas de extensão."""
            _, pos = pilha.pop()
            if len(pilha) == 1 and tag in ('game', 'folder'):
                self.jogos[-1]['@fim'] = parser.CurrentByteIndex
            if len(pilha) != 2 or pilha[1][0] not in ('game', 'folder'):
                return
            end = parser.CurrentByteIndex
            start = bruto.index(b'>', pos) + 1
            trecho = bruto[start:end]
            if tag in ('path', 'name', 'releasedate'):
                exigir(tag not in self.jogos[-1], f'campo repetido: {tag}')
            if b'<' in trecho or bruto[start - 2:start] == b'/>':
                # Valor estruturado ou autocontido não admite substituição de texto.
                self.jogos[-1][tag] = ''.join(textos).strip() if b'<' in trecho else ''
                return
            texto = ''.join(textos).strip()
            jogo = self.jogos[-1]
            jogo[tag] = texto
            self.campos.append((jogo, tag, texto, start, end))

        def abrir(tag, attrs):
            """Zera o buffer somente na abertura de novo elemento."""
            textos.clear()
            inicio(tag, attrs)

        textos = []
        parser.StartDoctypeDeclHandler = lambda *_: exigir(False, 'DTD não permitido')
        parser.StartElementHandler = abrir
        parser.CharacterDataHandler = textos.append
        parser.EndElementHandler = fim
        parser.Parse(bruto, True)
        self.games = [j for j in self.jogos if j['@tipo'] == 'game']
        exigir(all(j.get('path') and j.get('name') for j in self.games), 'jogo sem path/name')
        exigir(len({j['path'].casefold() for j in self.games}) == len(self.games),
               'path duplicado ou conflito de caixa')

    def editar(self, campo, valor):
        """Agenda só o texto do campo selecionado estruturalmente."""
        _, _, anterior, inicio, fim = campo
        if anterior != valor:
            self.mudancas[inicio] = (fim, escape(valor).encode())

    def resultado(self):
        """Monta em uma passagem e valida o XML antes da gravação."""
        if not self.mudancas:
            return self.bruto
        partes, pos = [], 0
        for inicio, (fim, valor) in sorted(self.mudancas.items()):
            partes.extend((self.bruto[pos:inicio], valor))
            pos = fim
        novo = b''.join([*partes, self.bruto[pos:]])
        exigir(len(Catalogo(novo).games) == len(self.games), 'cardinalidade XML')
        return novo


def chave(titulo):
    """Normaliza caixa, espaços e Unicode sem descartar edição, ID ou disco."""
    return ' '.join(unicodedata.normalize('NFC', titulo).casefold().split())


def fontes(caminho, config=None):
    """Indexa evidências importadas por sistema, provedor local, título e ID."""
    if config is None:
        config = json.loads(caminho.read_text('utf-8-sig'))
    exigir(config['versao'] == 1, 'versão de fontes incompatível')
    indice = {}
    for item in config['jogos']:
        k = item['sistema'], item['id'], chave(item['titulo'])
        exigir(k not in indice and item['origem'] and (item['id'] or item.get('caminho')), f'fonte ambígua: {k}')
        if item.get('data') is not None:
            dt.date.fromisoformat(item['data'])
        indice[k] = item
    return indice


def aplicavel(fonte, jogo):
    """Vincula a evidência à região e ao caminho quando declarados."""
    return (fonte and fonte.get('data') and
            fonte.get('caminho', jogo['path']) == jogo['path'] and
            fonte.get('regiao', jogo.get('region')) == jogo.get('region'))


def datas(catalogo, sistema, indice, eventos):
    """Converte datas completas ou preenche sentinela com evidência inequívoca."""
    conhecidas = {}
    identidade = defaultdict(int)
    for jogo in catalogo.games:
        identidade[jogo['@id'], chave(jogo['name'])] += 1
    for jogo in catalogo.games:
        if 'releasedate' in jogo:
            continue
        k = jogo['@id'], chave(jogo['name'])
        fonte = indice.get((sistema, *k))
        if not aplicavel(fonte, jogo) or identidade[k] != 1:
            eventos.append(['revisar-data', jogo['path'], None])
            continue
        data = dt.date.fromisoformat(fonte['data'])
        novo = data.strftime('%Y%m%dT000000')
        acrescentar(catalogo, jogo, [f'<releasedate>{novo}</releasedate>'])
        conhecidas[jogo['path']] = data.isoformat()
        eventos.append(['data', jogo['path'], None, novo, fonte['origem']])
    for campo in catalogo.campos:
        jogo, tag, valor, *_ = campo
        if tag != 'releasedate' or jogo['@tipo'] != 'game':
            continue
        origem = 'gamelist.xml'
        if valor in ('00000000T000000', ''):
            fonte = indice.get((sistema, jogo['@id'], chave(jogo['name'])))
            if not aplicavel(fonte, jogo) or identidade[jogo['@id'], chave(jogo['name'])] != 1:
                eventos.append(['revisar-data', jogo['path'], valor])
                continue
            data = dt.date.fromisoformat(fonte['data'])
            origem = fonte['origem']
            novo = data.strftime('%Y%m%dT000000')
        elif re.fullmatch(r'\d{4}/\d\d/\d\d', valor):
            data = dt.datetime.strptime(valor, '%Y/%m/%d').date()
            novo = data.strftime('%Y%m%dT000000')
        elif re.fullmatch(r'\d{8}T\d{6}', valor):
            data = dt.datetime.strptime(valor, '%Y%m%dT%H%M%S').date()
            novo = valor
        else:
            eventos.append(['revisar-data', jogo['path'], valor])
            continue
        conhecidas[jogo['path']] = data.isoformat()
        if valor != novo:
            catalogo.editar(campo, novo)
            eventos.append(['data', jogo['path'], valor, novo, origem])
    return conhecidas


def derivados(pasta, catalogo, datas_xml, midias, eventos):
    """Corrige só vínculos unívocos. Exportações históricas ficam intocadas."""
    nomes, bases = defaultdict(list), defaultdict(list)
    for jogo in catalogo.games:
        nomes[chave(jogo['name'])].append(jogo['path'])
        bases[Path(jogo['path']).name.casefold()].append(jogo['path'])

    def resolver(titulo, antigo, parcial):
        """Exige correspondência de título, sistema, extensão e arquivo existente."""
        opcoes = nomes[chave(titulo)]
        if len(opcoes) != 1:
            return None
        alvo = opcoes[0]
        nome = Path(alvo).name
        if parcial and len(bases[nome.casefold()]) != 1:
            return None
        if Path(antigo).suffix.lower() != Path(alvo).suffix.lower():
            return None
        if not filho(pasta, alvo).is_file():
            return None
        if antigo != (nome if parcial else alvo) and filho(pasta, antigo).exists():
            return None
        return alvo

    csv_path = filho(pasta, pasta.name + '_gamestick.csv')
    if csv_path.is_file():
        bruto = csv_path.read_bytes()
        linhas = bruto.decode('utf-8-sig').splitlines(True)
        for i, linha in enumerate(linhas):
            row = next(csv.reader([linha], strict=True))
            exigir(len(row) == 5 and row[3] == pasta.name and row[4] == '', csv_path)
            anterior = row[0]
            if anterior.casefold() in bases:
                continue
            alvo = resolver(row[1], anterior, True) if chave(row[1]) == chave(row[2]) else None
            if not alvo:
                eventos.append(['revisar-csv', anterior])
                continue
            nome = Path(alvo).name
            exigir(linha.startswith(f'"{anterior}",') and '"' not in nome, csv_path)
            linhas[i] = f'"{nome}"' + linha[len(anterior)+2:]
            eventos.append(['csv', anterior, nome])
        yield csv_path, bruto, codificar(linhas, bruto)

    txt = filho(pasta, 'metadata.txt')
    if not txt.is_file():
        return
    bruto = txt.read_bytes()
    linhas = bruto.decode('utf-8-sig').splitlines(True)
    titulo, alvo = '', None
    # Só propaga novas datas verificadas para a ficha correspondente.
    novas = {e[1] for e in eventos if e[0] == 'data' and e[2] is None}
    for i, linha in enumerate(linhas):
        prefixo, sep, valor = linha.rstrip('\r\n').partition(': ')
        if not sep:
            continue
        novo = valor
        if prefixo == 'collection':
            exigir(valor == pasta.name, txt)
            titulo, alvo = '', None
        elif prefixo == 'game':
            titulo, alvo = valor, None
        elif prefixo == 'file':
            alvo = valor if valor in datas_xml else resolver(titulo, valor, False)
            if alvo:
                novo = alvo
                if alvo in novas and nomes[chave(titulo)] == [alvo] and linha.endswith('\n'):
                    seguintes = []
                    for prox in linhas[i+1:]:
                        if prox.startswith(('collection: ', 'game: ')):
                            break
                        seguintes.append(prox)
                    if not any(x.startswith('release:') for x in seguintes):
                        quebra = '\r\n' if linha.endswith('\r\n') else '\n'
                        linhas[i] = prefixo + sep + alvo + quebra + 'release: ' + datas_xml[alvo] + quebra
                        eventos.append(['txt-data', alvo, datas_xml[alvo]])
                        continue
            elif valor not in datas_xml:
                eventos.append(['revisar-txt', valor])
        elif prefixo == 'release' and valor == '0000-00-00' and alvo in datas_xml:
            novo = datas_xml[alvo]
        elif prefixo.startswith('assets.') and valor in midias:
            novo = midias[valor]
        if novo != valor:
            linhas[i] = prefixo + sep + novo + linha[len(prefixo+sep+valor):]
            eventos.append(['txt', valor, novo])
    yield txt, bruto, codificar(linhas, bruto)


def codificar(linhas, original):
    """Preserva BOM e finais de linha originais dos derivados."""
    return ''.join(linhas).encode('utf-8-sig' if original.startswith(b'\xef\xbb\xbf') else 'utf-8')


def metadados_locais(pasta, catalogo, eventos):
    """Importa apenas campos ausentes de uma ficha TXT única com mesma identidade."""
    arquivo = filho(pasta, 'metadata.txt')
    if not arquivo.exists():
        return
    fichas = defaultdict(list)
    permitidos = ('developer', 'publisher', 'genre', 'players')
    for bloco in arquivo.read_text('utf-8-sig').split('collection: ')[1:]:
        linhas = bloco.splitlines()
        if not linhas or linhas[0].strip() != pasta.name:
            continue
        pares = [linha.split(': ', 1) for linha in linhas[1:]
                 if re.match(r'^(game|file|developer|publisher|genre|players|x-id): ', linha)]
        ficha = dict(pares)
        exigir(len(pares) == len(ficha), f'campo repetido no TXT de {pasta.name}')
        if 'file' in ficha and 'game' in ficha:
            fichas[ficha['file']].append(ficha)
    for jogo in catalogo.games:
        candidatos = fichas.get(jogo['path'], [])
        if len(candidatos) != 1:
            if len(candidatos) > 1:
                eventos.append(['revisar-ficha', jogo['path']])
            continue
        ficha = candidatos[0]
        if chave(ficha['game']) != chave(jogo['name']):
            continue
        if ficha.get('x-id') and jogo['@id'] and ficha['x-id'] != jogo['@id']:
            eventos.append(['revisar-id', jogo['path']])
            continue
        inserir = []
        for campo in permitidos:
            valor = ficha.get(campo, '').strip()
            if campo not in jogo and valor and valor.casefold() not in {'unknown','n/a','-','?'}:
                inserir.append(f'<{campo}>{escape(valor)}</{campo}>')
                eventos.append(['importar', jogo['path'], campo, valor, 'metadata.txt'])
        if inserir:
            exigir(filho(pasta, jogo['path']).is_file(), jogo['path'])
            acrescentar(catalogo, jogo, inserir)


def acrescentar(catalogo, jogo, campos):
    """Acumula campos da mesma ficha sem apagar inserções anteriores."""
    pos = jogo['@fim']
    quebra = '\r\n' if b'\r\n' in catalogo.bruto else '\n'
    texto = '  ' + (quebra + '    ').join(campos) + quebra + '  '
    anterior = catalogo.mudancas.get(pos, (pos, b''))[1]
    catalogo.mudancas[pos] = (pos, anterior + texto.encode())

# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia.
"""Scrapy entrega as imagens ao importador do projeto."""

import argparse
import hashlib
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from contextlib import ExitStack
from pathlib import Path
from urllib.parse import quote

import scrapy
from PIL import Image
from scrapy.crawler import CrawlerProcess

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arcade  # noqa: E402
import caixas3d  # noqa: E402
import entrada  # noqa: E402
import screenscraper  # noqa: E402
from automatizar import trava  # noqa: E402
from catalogo import (  # noqa: E402
    Catalogo,
    acrescentar,
    chave,
    exigir,
    filho,
)
from midias import digest  # noqa: E402

REPOS = {
    'n64': 'Nintendo_-_Nintendo_64',
    'nes': 'Nintendo_-_Nintendo_Entertainment_System',
    'snes': 'Nintendo_-_Super_Nintendo_Entertainment_System',
    'megadrive': 'Sega_-_Mega_Drive_-_Genesis',
    'psx': 'Sony_-_PlayStation',
    'ps2': 'Sony_-_PlayStation_2',
}
REG = {
    'br': 'Brazil',
    'pt': 'Portugal',
    'us': 'USA',
    'eu': 'Europe',
    'jp': 'Japan',
    'au': 'Australia',
    'wor': 'World',
}
PAPEIS = {
    'thumbnail': ('Named_Boxarts', 'image'),
    'image': ('Named_Snaps', 'screenshots'),
}
LOCAL = '.retrodata-local/'
MAX = 8 << 20


def configurar(raiz):
    cfg = json.loads(filho(raiz, 'config/scraper.json').read_bytes())
    cfg.setdefault('caixas3d_publicas', True)
    exigir(
        type(cfg['caixas3d_publicas']) is bool,
        'caixas3d_publicas inválido',
    )
    cfg.setdefault('screenscraper', True)
    exigir(
        type(cfg['screenscraper']) is bool, 'screenscraper inválido'
    )
    exigir(
        cfg['versao'] == 1
        and set(cfg)
        == {
            'versao',
            'screenscraper',
            'caixas3d_publicas',
            'sistemas',
            'mercados',
            'limite',
            'campos',
            'intervalo',
            'dias_cache',
            'ajustes',
        },
        'configuração incompatível',
    )
    for k, permitidos in [
        ('mercados', REG),
        ('sistemas', REPOS),
        ('campos', PAPEIS),
    ]:
        v = cfg[k]
        exigir(
            isinstance(v, list)
            and v
            and len(v) == len(set(v))
            and set(v) <= permitidos.keys(),
            k,
        )
    for k, mi, ma in [
        ('limite', 1, 500),
        ('intervalo', 60, 86400),
        ('dias_cache', 0, 90),
    ]:
        exigir(type(cfg[k]) is int and mi <= cfg[k] <= ma, k)
    exigir(isinstance(cfg['ajustes'], list), 'ajustes inválidos')
    vistos = set()
    for a in cfg['ajustes']:
        exigir(
            set(a)
            <= {
                'sistema',
                'caminho',
                'id',
                'sha256',
                'nome',
                'regiao',
                'titulo_fonte',
            }
            and a['sistema'] in REPOS,
            'ajuste inválido',
        )
        k = a['sistema'], a['caminho']
        exigir(
            k not in vistos
            and re.fullmatch('[0-9a-f]{64}', a['sha256'])
            and a['id'],
            'ajuste sem identidade única',
        )
        vistos.add(k)
        if 'regiao' in a:
            exigir(a['regiao'] in REG, 'mercado desconhecido')
        for campo in ['nome', 'titulo_fonte']:
            if campo in a:
                t = a[campo]
                exigir(
                    t == t.strip()
                    and 0 < len(t) <= 160
                    and t.isprintable(),
                    'título inválido',
                )
    return cfg


def regiao_snes(p, j):
    """Lê só um cartucho conferido em memória. Não infere idioma."""
    import zlib

    import py7zr
    from py7zr.io import BytesIOFactory

    if not (
        j.get('md5')
        and j.get('hash')
        and j['@id']
        and 0 < p.stat().st_size <= MAX
    ):
        return None
    b = p.read_bytes()
    if p.suffix.lower() == '.7z':
        with py7zr.SevenZipFile(
            io.BytesIO(b), max_extract_size=MAX
        ) as z:
            if z.needs_password() or len(z.list()) != 1:
                return None
            m = z.list()[0]
            if (
                not m.is_file
                or m.is_symlink
                or not 0 < m.uncompressed <= MAX
                or not re.fullmatch(
                    r'[^/\\:]+\.(sfc|smc)', m.filename, re.I
                )
            ):
                return None
            destino = BytesIOFactory(MAX)
            z.extractall(factory=destino, enable_symlink=False)
            b = destino.get(m.filename).read()
    elif p.suffix.lower() not in ('.sfc', '.smc'):
        return None
    if (
        hashlib.md5(b, usedforsecurity=False).hexdigest()
        != j['md5'].lower()
        or f'{zlib.crc32(b):08x}' != j['hash'].lower()
        or len(b) % 32768 not in (0, 512)
    ):
        return None
    rom = b[len(b) % 32768 :]
    validos = []
    for pos, modos in [(0x7FC0, (32, 48)), (0xFFC0, (33, 49))]:
        cab = rom[pos : pos + 64]
        if len(cab) != 64 or cab[21] not in modos or cab[61] < 128:
            continue
        complemento = int.from_bytes(cab[28:30], 'little')
        soma = int.from_bytes(cab[30:32], 'little')
        if soma ^ complemento == 65535 and soma == sum(rom) % 65536:
            validos.append({0: 'jp', 1: 'us', 2: 'eu'}.get(cab[25]))
    return validos[0] if len(validos) == 1 else None


def automaticos(raiz, s, cat, cfg):
    """A região declarada tem precedência."""
    import copy

    ativo = copy.deepcopy(cfg)
    if s != 'snes':
        return ativo
    manuais = {
        a['caminho'] for a in cfg['ajustes'] if a['sistema'] == s
    }
    for j in cat.games:
        if 'region' in j or j['path'] in manuais:
            continue
        p = filho(raiz, 'roms/snes/' + j['path'].removeprefix('./'))
        try:
            h = digest(p)
            cod = regiao_snes(p, j)
            if cod and cod in cfg['mercados'] and digest(p) == h:
                ativo['ajustes'].append(
                    dict(
                        sistema=s,
                        caminho=j['path'],
                        id=j['@id'],
                        sha256=h,
                        regiao=cod,
                    )
                )
        except Exception as erro:
            print(
                'Cabeçalho indisponível',
                j['path'],
                type(erro).__name__,
            )
    return ativo


def corrigir(cat, raiz, sistema, cfg):
    """Só evidência explícita por sistema, arquivo, ID e SHA-256."""
    jogos = {j['path']: j for j in cat.games}
    aliases = {}
    for a in cfg['ajustes']:
        if a['sistema'] != sistema:
            continue
        j = jogos[a['caminho']]
        p = filho(
            raiz,
            'roms/' + sistema + '/' + j['path'].removeprefix('./'),
        )
        exigir(
            j['@id'] == a['id'] and digest(p) == a['sha256'],
            'edição divergente',
        )
        aliases[j['path']] = a.get('titulo_fonte')
        for campo, k in [('name', 'nome'), ('region', 'regiao')]:
            if k not in a or a[k] == j.get(campo):
                continue
            valor = a[k]
            if campo == 'name':
                marcadores = r'\[[0-9]+\]|\([^)]*\)'
                exigir(
                    re.findall(marcadores, j[campo])
                    == re.findall(marcadores, valor),
                    'marcadores divergentes',
                )
            if campo in j:
                campos = [
                    c
                    for c in cat.campos
                    if c[0] is j and c[1] == campo
                ]
                exigir(len(campos) == 1, 'campo não editável')
                cat.editar(campos[0], valor)
            else:
                exigir(campo == 'region', 'nome obrigatório')
                acrescentar(cat, j, [f'<region>{valor}</region>'])
            j[campo] = valor
    return aliases


def escolhas(j, cfg, alias=None):
    """Nunca interpreta uma tradução (BR) como mercado da edição."""
    titulo = alias or j['name']
    regioes = set(j.get('region', '').lower().split(','))
    if not alias:
        titulo = re.sub(
            r'\.(?:nes|z64|smd|bin|md|sfc|smc)$',
            '',
            titulo,
            flags=re.I,
        )
        m = re.search(r'\s*\[(\d+)\]$', titulo)
        if m:
            if m[1] != j['@id']:
                return []
            titulo = titulo[: m.start()]
        for cod, nome in REG.items():
            final = ' (' + nome + ')'
            if titulo.casefold().endswith(final.casefold()):
                if cod not in regioes:
                    return []
                titulo = titulo[: -len(final)]
                regioes = {cod}
        # (BR) e (PT) são preservados no XML e no nome da mídia.
        titulo = re.sub(r'\s+\((BR|PT)\)$', '', titulo, flags=re.I)
        titulo = re.sub(
            r'\.(nes|z64|sfc|smc|md|smd|bin)$', '', titulo, flags=re.I
        )
    return [
        (cod, chave(titulo + ' (' + REG[cod] + ').png'))
        for cod in cfg['mercados']
        if cod in regioes
    ]


def indice(arvore):
    exigir(not arvore['truncated'], 'índice truncado')
    registros = {}
    for e in arvore['tree']:
        if e.get('type') != 'blob' or not 0 < e.get('size', 0) <= MAX:
            continue
        nome = e['path']
        if (
            nome.count('/') != 1
            or '\\' in nome
            or not nome.endswith('.png')
        ):
            continue
        exigir(
            re.fullmatch('[0-9a-f]{40}', e['sha']), 'objeto inválido'
        )
        pasta, arq = nome.split('/')
        lang = re.fullmatch(
            r'(.+) \(([A-Za-z]{2}(?:,[A-Za-z]{2})+)\)\.png', arq
        )
        if lang:
            k = (
                pasta,
                chave(lang[1] + '.png'),
                tuple(sorted(lang[2].lower().split(','))),
            )
        else:
            k = pasta, chave(arq), ()
        registros[k] = None if k in registros else e
    return registros


def validar(b, e):
    exigir(0 < len(b) == e['size'] <= MAX, 'tamanho inválido')
    obj = b'blob ' + str(len(b)).encode() + b'\0' + b
    exigir(
        hashlib.sha1(obj, usedforsecurity=False).hexdigest()
        == e['sha'],
        'blob divergente',
    )
    try:
        verificar_imagem(b, ['PNG'])
    except (SyntaxError, Image.DecompressionBombError) as e:
        raise ValueError('imagem inválida') from e
    return hashlib.sha256(b).hexdigest()


def verificar_imagem(b, formatos):
    exigir(0 < len(b) <= MAX, 'tamanho inválido')
    with Image.open(io.BytesIO(b), formats=formatos) as im:
        exigir(
            im.width * im.height <= 16000000 and not im.is_animated,
            'dimensões ou animação',
        )
        im.verify()
    with Image.open(io.BytesIO(b), formats=formatos) as im:
        im.load()
        return 'png' if im.format == 'PNG' else 'jpg'


def gravar_midia(area, conteudos, campo, b, ext):
    h = hashlib.sha256(b).hexdigest()
    if h not in conteudos:
        sub = 'image' if campo == 'boxart' else PAPEIS[campo][1]
        nome = f'./media/{sub}/{h}.{ext}'
        p = filho(area, nome)
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open('xb') as f:
            f.write(b)
        conteudos[h] = nome
    return conteudos[h], h


def alternativas(estado, cliente, publicas, j, tentar_ss):
    cfg = estado['cfg']
    sistema = estado['sistema']
    ident = j.get('@id', '')
    opcoes = escolhas(j, cfg, estado['aliases'].get(j['path']))
    mercados = [cod for cod, _ in opcoes]
    if not mercados and j.get('region'):
        return
    if 'wor' in cfg['mercados'] and 'wor' not in mercados:
        mercados.append('wor')
    ss = cliente.opcoes(sistema, ident, mercados) if tentar_ss else ()
    for tipo in ('box-3D', 'box-2D'):
        if tipo == 'box-2D' and 'thumbnail' in j:
            return
        for opcao in ss or ():
            if opcao[0] != tipo:
                continue
            b = cliente.imagem(sistema, ident, opcao)
            if b:
                yield tipo, opcao[1], b, 'ScreenScraper', None
        if tipo == 'box-3D' and publicas:
            for cod, b, repo, obj in publicas.capas(opcoes):
                yield tipo, cod, b, repo, obj


def preferir_caixas(estado, cliente, publicas=None):
    cfg = estado['cfg']
    if 'thumbnail' not in cfg['campos']:
        return 'desativado'
    consultas = 0
    for j in estado['jogos']:
        if len(estado['conteudos']) >= cfg['limite']:
            break
        if 'thumbnail' in j and 'boxart' in j:
            continue
        ss = bool(
            cfg['screenscraper']
            and cliente.acesso
            and consultas < cfg['limite']
            and re.fullmatch('[1-9][0-9]{0,11}', j.get('@id', ''))
        )
        if not ss and not publicas:
            continue
        consultas += int(ss)
        for tipo, cod, b, fonte, obj in alternativas(
            estado, cliente, publicas, j, ss
        ):
            campos = [
                k
                for k in ('thumbnail', 'boxart')
                if k not in j
                and (tipo == 'box-3D' or k == 'thumbnail')
            ]
            try:
                ext = verificar_imagem(b, ['PNG', 'JPEG'])
            except (
                OSError,
                ValueError,
                SyntaxError,
                Image.DecompressionBombError,
            ):
                continue
            nome, h = gravar_midia(
                estado['area'], estado['conteudos'], campos[0], b, ext
            )
            for campo in campos:
                item = dict(
                    jogo=j['path'],
                    campo=campo,
                    mercado=cod,
                    entrada=nome,
                    sha256=h,
                    fonte=fonte,
                    tipo=tipo,
                )
                if obj:
                    item.update(
                        objeto=obj, versao=caixas3d.VERSOES[fonte]
                    )
                estado['itens'].append(item)
            break
    return cliente.estado if cfg['screenscraper'] else 'desativado'


class Receber:
    """O Scrapy só grava na área descartável, por conteúdo."""

    @classmethod
    def from_crawler(cls, crawler):
        obj = cls()
        obj.crawler = crawler
        return obj

    def process_item(self, item):
        spider = self.crawler.spider
        dados = item.pop('dados')
        validar(dados, item['objeto'])
        item['entrada'], item['sha256'] = gravar_midia(
            spider.area, spider.conteudos, item['campo'], dados, 'png'
        )
        item['fonte'] = 'Libretro'
        spider.itens.append(item)
        return item


class Capas(scrapy.Spider):
    name = 'retrodata'
    custom_settings = {'ITEM_PIPELINES': {Receber: 100}}

    async def start(self):
        self.esperados = len(self.itens)
        self.caixas_prontas = any(
            i['tipo'] == 'box-3D' for i in self.itens
        )
        self.cobertos = {(i['jogo'], i['campo']) for i in self.itens}
        self.disponiveis = self.cfg['limite'] - len(self.conteudos)
        if self.disponiveis <= 0 or not any(
            c not in j and (j['path'], c) not in self.cobertos
            for j in self.jogos
            for c in self.cfg['campos']
        ):
            return
        repo = REPOS[self.sistema]
        self.repo = 'libretro-thumbnails/' + repo
        p = self.cache
        if (
            p.is_file()
            and not self.atualizar
            and 0
            <= time.time() - p.stat().st_mtime
            < 86400 * self.cfg['dias_cache']
        ):
            try:
                arvore = json.loads(p.read_bytes())
                indice(arvore)
            except (ValueError, KeyError, TypeError):
                pass
            else:
                for req in self.buscar(arvore):
                    yield req
                return
        yield scrapy.Request(
            'https://api.github.com/repos/'
            + self.repo
            + '/git/trees/master?recursive=1',
            callback=self.catalogar,
            errback=self.falha,
            meta={'download_maxsize': 48 << 20},
        )

    def falha(self, failure):
        # Um erro de transporte no último provedor não descarta
        # caixas já validadas. Erros de integridade ainda bloqueiam.
        if self.caixas_prontas:
            grupo = failure.request.cb_kwargs.get('grupo', [])
            self.esperados -= len(grupo)
            self.ausentes.extend(
                [i['jogo'], i['campo']] for i in grupo
            )
            aviso = 'Libretro indisponível. Repetir a consulta.'
            if aviso not in self.avisos_3d:
                self.avisos_3d.append(aviso)
            return
        self.erros.append(failure.getErrorMessage()[:140])

    def catalogar(self, response):
        arvore = json.loads(response.body)
        indice(arvore)
        arcade.publicar(self.cache, arvore)
        yield from self.buscar(arvore)

    def buscar(self, arvore):
        idx = indice(arvore)
        pedidos = {}
        for j in self.jogos:
            for campo in self.cfg['campos']:
                if campo in j or (j['path'], campo) in self.cobertos:
                    continue
                for cod, titulo in escolhas(
                    j, self.cfg, self.aliases.get(j['path'])
                ):
                    langs = tuple(
                        sorted(
                            filter(
                                None,
                                j.get('lang', '').lower().split(','),
                            )
                        )
                    )
                    pasta = PAPEIS[campo][0]
                    obj = idx.get((pasta, titulo, langs)) or idx.get(
                        (pasta, titulo, ())
                    )
                    if obj:
                        item = dict(
                            jogo=j['path'],
                            campo=campo,
                            mercado=cod,
                            objeto=obj,
                        )
                        pedidos.setdefault(obj['path'], []).append(
                            item
                        )
                        break
                else:
                    self.ausentes.append([j['path'], campo])
        for nome, grupo in sorted(pedidos.items())[
            : self.disponiveis
        ]:
            self.esperados += len(grupo)
            caminho = quote(nome, safe='/')
            url = (
                'https://raw.githubusercontent.com/'
                + self.repo
                + '/master/'
                + caminho
            )
            reserva = (
                'https://cdn.jsdelivr.net/gh/'
                + self.repo
                + '@master/'
                + caminho
            )
            yield scrapy.Request(
                url,
                callback=self.imagem,
                errback=self.repetir,
                cb_kwargs=dict(grupo=grupo, reserva=reserva),
            )

    def repetir(self, failure):
        kw = failure.request.cb_kwargs
        yield scrapy.Request(
            kw['reserva'],
            callback=self.imagem,
            errback=self.falha,
            cb_kwargs=dict(grupo=kw['grupo']),
        )

    def imagem(self, response, grupo, reserva=None):
        for item in grupo:
            yield dict(item, dados=response.body, url=response.url)


def processar(raiz, sistema, cfg, area, original, itens, aplicar):
    """A mesma transação decide XML, mídia nova e controles."""
    nome = area.relative_to(raiz).as_posix()
    manifesto = {
        'versao': 1,
        'sistema': sistema,
        'itens': [
            {k: i[k] for k in ('jogo', 'campo', 'entrada')}
            for i in itens
        ],
    }
    arcade.publicar(filho(area, 'manifesto.json'), manifesto)
    fontes = (
        list(entrada.comparar(raiz, sistema, area=nome))
        if itens
        else []
    )
    por_nome = {i['entrada']: i['sha256'] for i in fontes}
    exigir(
        all(por_nome[i['entrada']] == i['sha256'] for i in itens),
        'entrada divergente',
    )
    return entrada.importar(
        raiz,
        sistema,
        fontes,
        aplicar,
        area=nome,
        original=original,
        preparar=lambda cat: corrigir(cat, raiz, sistema, cfg),
        controles=True,
    )


def relatorio(local, rel):
    """Mantém um resumo legível da última execução de cada sistema."""
    s = rel['sistema']
    tit = 'Aplicação' if rel['aplicar'] else 'Simulação'
    linhas = [
        f'{tit} | {s.upper()}',
        f'Operações em arquivos — {rel["alteracoes"]}',
        'ScreenScraper — ' + rel.get('screenscraper', 'sem consulta'),
        *rel.get('avisos_3d', []),
        '',
    ]
    for a in rel['ajustes']:
        nome = a.get('nome', 'manter')
        regiao = a.get('regiao', 'manter')
        linhas.append(
            f'{a["caminho"]}  |  nome {nome}  |  região {regiao}'
        )
    detalhes = {(i['jogo'], i['campo']): i for i in rel['coletados']}
    for a in rel['plano']:
        i = detalhes[a['jogo'], a['campo']]
        papel = i.get('tipo') or (
            'capa' if a['campo'] == 'thumbnail' else 'captura'
        )
        papel += ' ' + i.get('fonte', '')
        linhas.append(f'{a["jogo"]}  |  {papel}  |  {i["mercado"]}')
        linhas.append('  ' + a['caminho'])
    linhas.extend(['', 'Sem correspondência segura'])
    linhas.extend(
        f'{nome}  |  {papel}'
        for nome, papel in rel['sem_correspondencia']
    )
    p = filho(local, 'scraper-' + s + '.txt')
    antes = p.read_bytes() if p.exists() else None
    b = ('\n'.join(linhas) + '\n').encode('utf-8-sig')
    if antes != b:
        arcade.salvar(p, b, antes)
    print(tit, '|', p)


def executar(raiz, cfg, sistemas, aplicar, atualizar):
    local = filho(raiz, '.retrodata-local')
    processo = CrawlerProcess(
        {
            'LOG_LEVEL': 'ERROR',
            'USER_AGENT': 'retrodata/1 (+https://github.com/jcempro/retrodata)',
            'COOKIES_ENABLED': False,
            'TELNETCONSOLE_ENABLED': False,
            'REDIRECT_ENABLED': False,
            'METAREFRESH_ENABLED': False,
            'HTTPPROXY_ENABLED': False,
            'DOWNLOAD_TIMEOUT': 25,
            'DOWNLOAD_MAXSIZE': MAX,
            'DOWNLOAD_DELAY': 0.3,
            'CONCURRENT_REQUESTS_PER_DOMAIN': 2,
            'RETRY_TIMES': 2,
            'ROBOTSTXT_OBEY': True,
            'LOGSTATS_INTERVAL': 0,
        }
    )
    cliente = screenscraper.Cliente()
    pendentes = []
    with ExitStack() as pilha:
        for s in sistemas:
            original = filho(
                raiz, 'roms/' + s + '/gamelist.xml'
            ).read_bytes()
            cat = Catalogo(original)
            efetiva = automaticos(raiz, s, cat, cfg)
            aliases = corrigir(cat, raiz, s, efetiva)
            staging = filho(local, 'entrada/' + s)
            staging.mkdir(exist_ok=True, parents=True)
            area = Path(
                pilha.enter_context(
                    tempfile.TemporaryDirectory(
                        dir=staging, prefix='.scraper-'
                    )
                )
            )
            crawler = processo.create_crawler(Capas)
            estado = dict(
                sistema=s,
                cfg=efetiva,
                area=area,
                jogos=cat.games,
                aliases=aliases,
                cache=filho(local, 'indice-' + s + '.json'),
                atualizar=atualizar,
                itens=[],
                conteudos={},
                erros=[],
                ausentes=[],
                esperados=0,
            )
            publicas = None
            if (
                cfg['caixas3d_publicas']
                and 'thumbnail' in cfg['campos']
            ):
                publicas = caixas3d.Publicas(
                    local, s, REPOS[s], cfg, atualizar, validar
                )
            estado['estado_ss'] = preferir_caixas(
                estado, cliente, publicas
            )
            estado['avisos_3d'] = (
                sorted(publicas.avisos) if publicas else []
            )
            processo.crawl(crawler, **estado)
            pendentes.append((s, original, crawler, estado))
        processo.start(install_signal_handlers=False)
        codigo = 0
        for s, original, crawler, info in pendentes:
            try:
                stats = crawler.stats.get_stats()
                exigir(
                    stats.get('finish_reason') == 'finished'
                    and not stats.get('log_count/ERROR')
                    and not stats.get('spider_exceptions/count')
                    and not info['erros']
                    and len(info['itens'])
                    == crawler.spider.esperados,
                    'coleta incompleta ' + str(info['erros'])[:400],
                )
                itens = sorted(
                    info['itens'],
                    key=lambda i: (i['jogo'], i['campo']),
                )
                saida, total = processar(
                    raiz,
                    s,
                    info['cfg'],
                    info['area'],
                    original,
                    itens,
                    aplicar,
                )
                rel = dict(
                    sistema=s,
                    aplicar=aplicar,
                    alteracoes=total,
                    coletados=itens,
                    screenscraper=info['estado_ss'],
                    avisos_3d=info['avisos_3d'],
                    ajustes=[
                        a
                        for a in info['cfg']['ajustes']
                        if a['sistema'] == s
                    ],
                    plano=saida,
                    sem_correspondencia=info['ausentes'],
                )
                arcade.publicar(
                    filho(local, 'scraper-' + s + '.json'), rel
                )
                relatorio(local, rel)
                print(
                    s,
                    'itens',
                    len(itens),
                    'alterações',
                    total,
                    'sem correspondência',
                    len(info['ausentes']),
                )
            except Exception as erro:
                print(
                    s,
                    'falha, confira o último backup',
                    erro,
                    file=sys.stderr,
                )
                codigo = 1
        return codigo


def organizar(raiz, sistema, aplicar):
    """Encaminha seleção unitária ao normalizador oficial."""
    exigir(
        sistema in ('nes', 'snes', 'megadrive', 'n64'),
        'cartucho não elegível',
    )
    ps = shutil.which('pwsh')
    exigir(ps, 'PowerShell 7 indisponível para o normalizador')
    script = filho(raiz, 'roms/NormalizaNomesROMs.ps1')
    for modo in (
        ['-VerifyOnly', '-Fix'] if aplicar else ['-VerifyOnly']
    ):
        subprocess.run(
            [
                ps,
                '-NoProfile',
                '-NonInteractive',
                '-File',
                str(script),
                modo,
                '-Sistemas',
                sistema,
            ],
            cwd=script.parent,
            check=True,
        )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        '--sistema', action='append', choices=sorted(REPOS)
    )
    cli.add_argument('--aplicar', action='store_true')
    cli.add_argument('--atualizar', action='store_true')
    cli.add_argument('--organizar-cartuchos', action='store_true')
    args = cli.parse_args()
    raiz = arcade.RAIZ
    cfg = configurar(raiz)
    sistemas = list(
        dict.fromkeys(
            args.sistema
            or [
                s
                for s in cfg['sistemas']
                if filho(
                    raiz, 'roms/' + s + '/gamelist.xml'
                ).is_file()
            ]
        )
    )
    exigir(
        sistemas and set(sistemas) <= set(cfg['sistemas']),
        'sistemas desabilitados',
    )
    with trava(raiz):
        if args.organizar_cartuchos:
            exigir(
                len(args.sistema or []) == 1
                and sistemas[0]
                in ('nes', 'snes', 'megadrive', 'n64'),
                'escolha um único sistema de cartuchos',
            )
            exigir(
                shutil.which('pwsh'),
                'normalizador requer PowerShell 7',
            )
        codigo = executar(
            raiz, cfg, sistemas, args.aplicar, args.atualizar
        )
        if args.organizar_cartuchos and not codigo:
            organizar(raiz, sistemas[0], args.aplicar)
        return codigo


if __name__ == '__main__':
    sys.exit(main())

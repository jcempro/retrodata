# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia.
"""Cliente de leitura da API2. Nunca entrega URLs ao Scrapy."""

import getpass
import hashlib
import http.client
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from xml.etree import ElementTree as ET

SISTEMAS = {
    'megadrive': '1',
    'nes': '3',
    'snes': '4',
    'n64': '14',
    'psx': '57',
    'ps2': '58',
}
BASE = 'https://api.screenscraper.fr/api2/'
CAMPOS = ('devid', 'devpassword', 'ssid', 'sspassword')
PREFIXO = 'RETRODATA_SS_'


def informar():
    if not sys.stdin.isatty():
        raise ValueError('Use um terminal interativo.')
    print(
        'Dados válidos somente nesta sessão. Conta pessoal opcional.'
    )
    dados = [
        getpass.getpass('ID de desenvolvedor '),
        getpass.getpass('Senha de desenvolvedor '),
        getpass.getpass('Usuário ScreenScraper (Enter para omitir) '),
    ]
    dados.append(
        getpass.getpass('Senha do usuário ') if dados[-1] else ''
    )
    if not dados[0] or not dados[1] or (dados[2] and not dados[3]):
        raise ValueError('Acesso incompleto.')
    for k, v in zip(CAMPOS, dados):
        os.environ[PREFIXO + k.upper()] = v


def credenciais():
    a = {k: os.environ.get(PREFIXO + k.upper(), '') for k in CAMPOS}
    if (
        not a['devid']
        or not a['devpassword']
        or bool(a['ssid']) != bool(a['sspassword'])
    ):
        return {}
    return {k: v for k, v in a.items() if v}


class Direto(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def candidatos(bruto, sistema, ident, regioes):
    texto = bruto.decode('utf-8-sig')
    if '<!DOCTYPE' in texto.upper():
        raise ValueError('DTD')
    xml = ET.fromstring(texto)
    jogos = xml.findall('.//jeu')
    if len(jogos) != 1:
        return
    j = jogos[0]
    s = j.find('systeme')
    if (
        j.get('id') != ident
        or s is None
        or s.get('id') != SISTEMAS[sistema]
    ):
        return
    for tipo in ('box-3D', 'box-2D'):
        for regiao in regioes:
            itens = [
                m
                for m in j.findall('medias/media')
                if m.get('type') == tipo and m.get('region') == regiao
            ]
            if len(itens) == 1:
                yield tipo, regiao, itens[0].get('md5', '').lower()


class Cliente:
    def __init__(self):
        self.acesso = credenciais()
        self.estado = (
            'disponível'
            if self.acesso
            else 'sem credenciais de API válidas'
        )
        self.http = urllib.request.build_opener(
            urllib.request.ProxyHandler({}), Direto()
        )
        self.proxima = 0
        self.falhas = 0

    def ler(self, rota, params, limite):
        if not self.acesso:
            return None
        time.sleep(max(0, self.proxima - time.monotonic()))
        url = (
            BASE
            + rota
            + '?'
            + urllib.parse.urlencode(
                dict(self.acesso, softname='retrodata', **params)
            )
        )
        try:
            with self.http.open(url, timeout=15) as resposta:
                b = resposta.read(limite + 1)
                if not 0 < len(b) <= limite:
                    raise ValueError('tamanho')
                self.falhas = 0
                return b
        except urllib.error.HTTPError as e:
            e.close()
            if e.code in (400, 404):
                return None
            self.estado = (
                'HTTP ' + str(e.code) + ', consultas suspensas'
            )
            self.acesso = {}
        except (OSError, ValueError, http.client.HTTPException):
            self.estado = 'falha de conexão ou tamanho'
            self.falhas += 1
            if self.falhas >= 2:
                self.acesso = {}
        finally:
            self.proxima = time.monotonic() + 1
        return None

    def opcoes(self, sistema, ident, regioes):
        if (
            not self.acesso
            or not re.fullmatch('[1-9][0-9]{0,11}', ident)
            or not regioes
        ):
            return
        sid = SISTEMAS[sistema]
        xml = self.ler(
            'jeuInfos.php',
            dict(output='xml', systemeid=sid, gameid=ident),
            4 << 20,
        )
        if not xml:
            return
        try:
            opcoes = list(candidatos(xml, sistema, ident, regioes))
        except (ET.ParseError, ValueError):
            self.estado = 'resposta de API inválida'
            self.acesso = {}
            return
        return opcoes

    def imagem(self, sistema, ident, opcao):
        sid = SISTEMAS[sistema]
        tipo, regiao, md5 = opcao
        b = self.ler(
            'mediaJeu.php',
            dict(
                systemeid=sid,
                jeuid=ident,
                media=f'{tipo}({regiao})',
            ),
            8 << 20,
        )
        if not b:
            return None
        if (
            md5
            and hashlib.md5(b, usedforsecurity=False).hexdigest()
            != md5
        ):
            self.estado = 'mídia divergente'
            return None
        return b

    def capas(self, sistema, ident, regioes):
        for opcao in self.opcoes(sistema, ident, regioes) or ():
            b = self.imagem(sistema, ident, opcao)
            if b:
                yield opcao[0], opcao[1], b

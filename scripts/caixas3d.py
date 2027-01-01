# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia.
"""Índices públicos com versão e integridade verificadas."""

import hashlib
import http.client
import json
import re
import time
import urllib.request
from urllib.parse import quote

from arcade import salvar
from catalogo import chave, exigir, filho
from screenscraper import Direto

JUSTME = 'Justme488/3-D-Box-Art'
PSX = 'xlenore/psx-covers'
PS2 = 'xlenore/ps2-covers'
VERSOES = {
    JUSTME: '92dc600403b035c25a2ea51100f7a0e914b89495',
    PSX: '2cf4ba0b378f0f18e09783e7e48eb26f0bb6f0fd',
    PS2: '08a8734ee31aca74a7471425f73384f16e29ecbc',
}
# SHA-256 da lista ordenada de [nome, tamanho, blob Git] por pasta.
INDICES = {
    'nes': (
        'db51cf3048dcbfe1d0e032d022fa8c8d'
        '62cdeaebe5e08b7af8b2afc014b09af1'
    ),
    'snes': (
        '2d1ea04c4708d886d213eb836c6d15bd'
        '076d3ae76b49f2fcd8665330bf30421f'
    ),
    'n64': (
        '9edfd9fe0cb24617e7dc25a8b7c6bdfb'
        'def6921bc091fb65476995bb8f069c29'
    ),
    'megadrive': (
        'cbe14d7130617f96ee97a2ace36f1e79'
        '0f83bf8135bc201e28cacd38b9a655f6'
    ),
    'psx': (
        '8fc22bf37fb112cacab5f22949218f50'
        '35a6454ecd5dae239be564201fa7e9e5'
    ),
    PSX: (
        '9a64057bb0939d0963d87e142f1b3c84'
        '45703080cafbac3f335c9c7cfdd75348'
    ),
    PS2: (
        '023566b1afde6aebad7bb87509744489'
        '9adfc7425ec4909ed940d33e97ae1ae6'
    ),
}
BASE_PS2 = (
    '69100cf66fecc5e0eaa88faa102baa39ae271faa383ea6880b06439034b1b73b'
)
GENERICAS = (
    '4835cf9fb0227a765edbaf2d3add08b5ff63b18e4184722007c1980aea1b3f3c'
)
BASE_PSX = (
    'cfe1bf5f05bd637710d95b338fbfba2d09f055586b31d59eb02f27ea0d1e09c5'
)
FALHAS = (
    OSError,
    ValueError,
    KeyError,
    TypeError,
    http.client.HTTPException,
    RecursionError,
)


def espelhos(repo, nome):
    ref = VERSOES[repo]
    caminho = quote(nome, safe='/')
    return (
        f'https://raw.githubusercontent.com/{repo}/{ref}/{caminho}',
        f'https://cdn.jsdelivr.net/gh/{repo}@{ref}/{caminho}',
    )


def reduzir(b):
    arvore = json.loads(b)
    exigir(arvore['truncated'] is False, 'índice truncado')
    nomes = sorted(
        [e['path'], e['size'], e['sha']]
        for e in arvore['tree']
        if e['type'] == 'blob' and e['path'].endswith('.png')
    )
    return json.dumps(nomes, separators=(',', ':')).encode()


def inserir(idx, nome, obj):
    # Uma segunda edição possível impede a escolha, mesmo sem capa.
    k = chave(nome)
    idx[k] = None if k in idx else obj


def por_nome(arquivos):
    idx = {}
    for nome, obj in arquivos.items():
        inserir(idx, nome, obj)
        m = re.fullmatch(
            r'(.+) \(([A-Za-z]+(?:, [A-Za-z]+)+)\)\.png', nome
        )
        if m:
            for mercado in m[2].split(', '):
                inserir(idx, f'{m[1]} ({mercado}).png', obj)
    return idx


def por_serial(repo, dados, arquivos, excluir=()):
    idx = {}
    if repo == PSX:
        for j in json.loads(dados):
            nome = j['name']
            for serial in j['codes']:
                if not re.fullmatch(
                    r'S[CL](US|ES|PS|PM)-\d{5}', serial
                ):
                    continue
                regiao = {
                    'US': 'USA',
                    'ES': 'Europe',
                    'PS': 'Japan',
                    'PM': 'Japan',
                }[serial[2:4]]
                if nome.endswith(' (' + regiao + ')'):
                    inserir(
                        idx,
                        nome + '.png',
                        arquivos.get(serial + '.png'),
                    )
        return idx
    # Subconjunto literal do GameIndex fixado, sem interpretar YAML.
    padrao = (
        r'^([A-Z]{4}-\d{5}):\n  name: ("[^"\n\\]+")'
        r'\n  region: "([^"\n]+)"$'
    )
    for serial, titulo, reg in re.findall(
        padrao, dados.decode('utf8'), re.M
    ):
        prefixo = serial[:4]
        if prefixo in ('SLUS', 'SCUS') and reg == 'NTSC-U':
            mercado = 'USA'
        elif (
            prefixo in ('SLES', 'SCES')
            and reg.startswith('PAL-')
            and reg != 'PAL-Unk'
        ):
            mercado = 'Europe'
        elif prefixo in ('SLPS', 'SLPM', 'SCPS') and reg == 'NTSC-J':
            mercado = 'Japan'
        else:
            continue
        obj = (
            None
            if serial in excluir
            else arquivos.get(serial + '.png')
        )
        inserir(
            idx, json.loads(titulo) + ' (' + mercado + ').png', obj
        )
    return idx


class Publicas:
    def __init__(
        self, local, sistema, pasta, cfg, atualizar, validar
    ):
        self.local = local
        self.sistema = sistema
        self.pasta = pasta.replace('_', ' ') + '/Named_Boxarts'
        self.dias = cfg['dias_cache']
        self.atualizar = atualizar
        self.validar = validar
        self.indices = {}
        self.avisos = set()
        self.http = urllib.request.build_opener(
            urllib.request.ProxyHandler({}), Direto()
        )
        self.proxima = 0
        self.falhas = {}

    def obter(self, url, limite):
        time.sleep(max(0, self.proxima - time.monotonic()))
        self.proxima = time.monotonic() + 0.5
        with self.http.open(url, timeout=12) as f:
            b = f.read(limite + 1)
        exigir(0 < len(b) <= limite, 'tamanho inválido')
        return b

    def indice(self, urls, h, arvore=False):
        p = filho(self.local, 'caixas3d/' + h)
        anterior = None
        limite = 8 << 20
        if p.is_file() and p.stat().st_size <= limite:
            anterior = p.read_bytes()
        bom = anterior and hashlib.sha256(anterior).hexdigest() == h
        if (
            bom
            and not self.atualizar
            and 0
            <= time.time() - p.stat().st_mtime
            < 86400 * self.dias
        ):
            return anterior
        for url in urls:
            try:
                b = self.obter(url, limite)
                if arvore:
                    b = reduzir(b)
                exigir(
                    hashlib.sha256(b).hexdigest() == h,
                    'índice divergente',
                )
            except FALHAS:
                continue
            try:
                p.parent.mkdir(parents=True, exist_ok=True)
                salvar(p, b, anterior)
            except (OSError, ValueError):
                self.avisos.add('Cache indisponível')
            return b
        if bom:
            self.avisos.add('Índice validado recuperado do cache')
            return anterior
        raise ValueError('sem índice verificado')

    def carregar(self, repo):
        arvore = repo == JUSTME
        pasta = self.pasta if arvore else 'covers/3d'
        chave_indice = self.sistema if arvore else repo
        api = f'https://api.github.com/repos/{repo}/git/trees/'
        url = api + VERSOES[repo] + ':' + quote(pasta)
        b = self.indice([url], INDICES[chave_indice], True)
        arquivos = {
            n: dict(path=pasta + '/' + n, size=t, sha=h)
            for n, t, h in json.loads(b)
            if 0 < t <= 8 << 20 and '/' not in n and '\\' not in n
        }
        if arvore:
            return por_nome(arquivos)
        if repo == PSX:
            base = self.indice(
                espelhos(repo, 'tools/gamedb.json'), BASE_PSX
            )
            return por_serial(repo, base, arquivos)
        base = self.indice(
            espelhos(repo, 'tools/GameIndex.yaml'), BASE_PS2
        )
        genericas = self.indice(
            espelhos(repo, 'generic_3d_cover_list.txt'), GENERICAS
        )
        return por_serial(
            repo, base, arquivos, set(genericas.decode().splitlines())
        )

    def capas(self, escolhas):
        fontes = {'ps2': (PS2,), 'psx': (JUSTME, PSX)}.get(
            self.sistema, (JUSTME,)
        )
        for cod, titulo in escolhas:
            for repo in fontes:
                if self.falhas.get(repo, 0) >= 2:
                    continue
                if repo not in self.indices:
                    try:
                        self.indices[repo] = self.carregar(repo)
                    except FALHAS:
                        self.avisos.add(
                            repo + ' sem índice verificado'
                        )
                        self.indices[repo] = {}
                obj = self.indices[repo].get(titulo)
                if not obj:
                    continue
                for url in espelhos(repo, obj['path']):
                    try:
                        b = self.obter(url, obj['size'])
                        self.validar(b, obj)
                    except FALHAS:
                        continue
                    self.falhas[repo] = 0
                    yield cod, b, repo, obj
                    break
                else:
                    self.falhas[repo] = self.falhas.get(repo, 0) + 1
                    self.avisos.add(
                        repo + ' com mídia indisponível ou inválida'
                    )

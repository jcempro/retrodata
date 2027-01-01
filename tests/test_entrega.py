# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia.
"""Contratos entre artefatos, sem iniciar jogos ou emuladores."""

import ast
import hashlib
import json
import re
import shlex
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
ES = ROOT / 'system/configs/emulationstation'
SCRIPTS = ROOT / 'scripts'
ROMS = ROOT / 'roms'
sys.path[:0] = [str(SCRIPTS), str(ES), str(ROOT / 'tests')]
import catalogo  # noqa: E402
import colecoes  # noqa: E402
import perfil_tv as tv  # noqa: E402
import retrodata_arcade as arcade  # noqa: E402
import retrodata_windows as windows  # noqa: E402
import revisao  # noqa: E402
import validar_plataforma as valida  # noqa: E402


def unicos(pares):
    obj = {}
    for k, v in pares:
        if k in obj:
            raise ValueError('chave repetida ' + k)
        obj[k] = v
    return obj


def ler(p):
    return json.loads(p.read_bytes(), object_pairs_hook=unicos)


class Entrega(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.conf = [
            linha.split('=', 1)
            for linha in (ROOT / 'system/batocera.conf')
            .read_text(encoding='utf8')
            .splitlines()
            if linha.strip()
            and not linha.lstrip().startswith(('#', ';'))
        ]
        cls.op = dict(cls.conf)
        cls.xml = {
            p.parent.name: catalogo.Catalogo(p.read_bytes()).games
            for p in ROMS.glob('*/gamelist.xml')
        }
        cls.jogos = {
            s + '/' + j['path'].removeprefix('./'): j
            for s, js in cls.xml.items()
            for j in js
        }
        cls.mapa = ler(ES / 'arcade-44.json')
        cls.pasta = ES / 'collections'
        cls.indice = ler(cls.pasta / 'retrodata.json')
        cls.listas = {
            k[7:-4]: (cls.pasta / k)
            .read_bytes()
            .decode()
            .splitlines()
            for k in cls.indice
        }

    def test_python_entrega(self):
        for p in [*SCRIPTS.glob('*.py'), *ES.glob('*.py')]:
            with self.subTest(script=p.name):
                arvore = ast.parse(
                    p.read_bytes(), str(p), feature_version=(3, 12)
                )
                compile(arvore, str(p), 'exec')
                if p.parent == ES:
                    for no in ast.walk(arvore):
                        if (
                            isinstance(no, ast.ImportFrom)
                            and no.module
                        ):
                            self.assertIn(
                                no.module.split('.')[0],
                                sys.stdlib_module_names
                                | {
                                    'homologar_44',
                                    'homologar_windows',
                                },
                            )
                        if isinstance(no, ast.Import):
                            for item in no.names:
                                self.assertIn(
                                    item.name.split('.')[0],
                                    sys.stdlib_module_names,
                                )

    def test_atalhos_manutencao(self):
        for nome, alvo in [
            ('Scraper.cmd', 'Scraper.ps1'),
            ('Monitorar.cmd', 'automatizar.py'),
            ('Scraper.ps1', 'scraper.py'),
        ]:
            self.assertIn(
                alvo, (SCRIPTS / nome).read_text(encoding='utf8')
            )
            self.assertTrue((SCRIPTS / alvo).is_file())

    def test_bash_sintaxe(self):
        bash = Path('C:/Program Files/Git/bin/bash.exe')
        if not bash.is_file():
            bash = shutil.which('bash')
        self.assertTrue(bash)
        p = ROMS / 'windows'
        arquivos = [p / 'windows.launcher.sh', *p.glob('*/*.pc')]
        for f in arquivos:
            b = f.read_bytes()
            self.assertNotIn(b'\r', b, f.name)
            self.assertNotIn(b'\0', b, f.name)
        subprocess.run(
            [
                str(bash),
                '-c',
                'for f; do bash -n -- "$f" || exit 1; done',
                'verificar',
                *[f.relative_to(p).as_posix() for f in arquivos],
            ],
            cwd=p,
            check=True,
            timeout=60,
        )

    def test_encaminhadores(self):
        p = ROMS / 'windows'
        pcs = {f.relative_to(p).as_posix() for f in p.glob('*/*.pc')}
        self.assertEqual(
            pcs, {j['path'][2:] for j in self.xml['windows']}
        )
        for nome in pcs:
            with self.subTest(pc=nome):
                linhas = (
                    (p / nome).read_text(encoding='utf8').splitlines()
                )
                corpo = [linhas[0]] + [
                    linha
                    for linha in linhas[1:]
                    if linha and not linha.startswith('#')
                ]
                self.assertEqual(corpo[:-1], windows.INICIO)
                self.assertIsNotNone(
                    windows.CHAMADA.fullmatch(corpo[-1])
                )

    def test_frontend(self):
        sistemas = {}
        for p in ES.glob('es_systems_*.cfg'):
            for node in ET.parse(p).findall('system'):
                nome = node.findtext('name')
                self.assertNotIn(nome, sistemas)
                cmd = shlex.split(node.findtext('command'))
                self.assertEqual(
                    cmd[:3], ['/usr/bin/python3', '-I', '-B']
                )
                self.assertEqual(cmd.count('%ROM%'), 1)
                self.assertEqual(
                    cmd[4:],
                    [
                        '%ROM%',
                        '%CONTROLLERSCONFIG%',
                        '-system',
                        '%SYSTEM%',
                        '-gameinfoxml',
                        '%GAMEINFOXML%',
                        '-systemname',
                        '%SYSTEMNAME%',
                    ],
                )
                sistemas[nome] = cmd[3]
        for s, script in [
            ('windows', 'retrodata_windows.py'),
            ('fbneo', 'retrodata_arcade.py'),
        ]:
            self.assertEqual(
                sistemas[s],
                '/userdata/system/configs/emulationstation/' + script,
            )
            self.assertTrue((ES / script).is_file())

    def test_config_unica(self):
        self.assertEqual(len(self.conf), len(self.op))
        self.assertEqual(
            self.op['global.retroarch.video_fullscreen'], 'true'
        )
        self.assertEqual(
            self.op['global.retroarch.video_force_aspect'], 'true'
        )

    def test_video(self):
        for s in ['global', *self.xml]:
            self.assertEqual(
                self.op[s + '.videomode'], 'max-1920x1080', s
            )
            self.assertEqual(self.op[s + '.bezel'], 'none', s)
        self.assertEqual(self.op['ps2.emulator'], 'pcsx2')
        self.assertEqual(self.op['ps2.pcsx2_resolution'], '1')
        self.assertEqual(self.op['ps2.pcsx2_ratio'], 'Auto 4:3/3:2')

    def test_presets(self):
        for tipo in ('anime', 'xbrz'):
            self.assertEqual(
                (ROOT / tv.destino(tipo)).read_bytes(),
                tv.preset(tipo),
            )
        for k, v in self.conf:
            if k.endswith('.shaderset') and v.startswith(
                'retrodata-'
            ):
                self.assertTrue(
                    (ROOT / tv.destino(v[10:])).is_file(), k
                )
                self.assertEqual(
                    self.op[k[:-9] + 'gfxbackend'],
                    tv.FILTROS[v[10:]][1],
                )

    def test_excecoes_por_jogo(self):
        for chave in self.op:
            if '[' in chave:
                m = re.fullmatch(r'(\w+)\["(.+)"\]\.[\w.]+', chave)
                self.assertIsNotNone(m, chave)
                self.assertIn(m[1] + '/' + m[2], self.jogos)

    def test_config_json(self):
        for p in [
            *(ROOT / 'config').glob('*.json'),
            *ES.glob('*.json'),
        ]:
            self.assertIsInstance(ler(p), dict)
        with self.assertRaises(ValueError):
            unicos([('a', 1), ('a', 2)])

    def test_bios_perfil(self):
        cfg = ler(ROOT / 'config/bios-44.json')
        self.assertEqual(cfg['versao'], 44)
        self.assertTrue(
            {'ps2', 'psx', 'neogeo'} <= cfg['sistemas'].keys()
        )
        for jogos in cfg['sistemas'].values():
            for caminho, hashes in jogos.items():
                self.assertTrue(caminho.startswith('bios/'))
                self.assertNotIn('..', caminho)
                self.assertTrue(hashes)
                for h in hashes:
                    self.assertRegex(h, '^[a-f0-9]{32}$')

    def test_drivers(self):
        cfg = ler(ROOT / 'config/arcade-opcionais-44.json')
        self.assertEqual(cfg['versao'], 44)
        for driver, crcs in cfg['opcionais'].values():
            self.assertRegex(
                cfg['drivers'][driver], r'^[a-f0-9]{64}$'
            )
            for crc in crcs:
                self.assertRegex(crc, '^[a-f0-9]{8}$')
        build = (ROOT / 'config/arcade-44.local.common').read_text(
            encoding='utf8'
        )
        for nucleo in ('FBALPHA', 'IMAME'):
            self.assertIn(
                'BR2_PACKAGE_LIBRETRO_' + nucleo + '=y',
                build.splitlines(),
            )

    def test_rotas_publicadas(self):
        self.assertEqual(self.mapa['versao'], 44)
        self.assertTrue(self.mapa['rotas'])
        for h, rotas in self.mapa['rotas'].items():
            self.assertRegex(h, r'^[0-9a-f]{64}$')
            self.assertTrue(rotas)
            for core, nome, tipo, dep in rotas:
                self.assertIn(core, arcade.CORES)
                self.assertRegex(nome, '^[a-z0-9_+-]{1,64}$')
                self.assertIn(tipo, ('zip', '7z'))
                self.assertTrue(
                    isinstance(dep, list) or dep in (None, 'neogeo')
                )

    def test_receitas(self):
        for h, (core, nome, fontes, partes) in self.mapa[
            'receitas'
        ].items():
            self.assertIn(
                [core, nome], [r[:2] for r in self.mapa['rotas'][h]]
            )
            self.assertTrue(fontes and partes)
            for arquivo, tamanho, crc, _ in partes:
                self.assertNotIn('..', Path(arquivo).parts)
                self.assertFalse(arquivo.startswith('/'))
                self.assertGreater(tamanho, 0)
                self.assertRegex(crc, '^[a-f0-9]{8}$')

    def test_colecoes_integrais(self):
        for nome, h in self.indice.items():
            self.assertRegex(nome, colecoes.NOME)
            b = (self.pasta / nome).read_bytes()
            self.assertEqual(hashlib.sha256(b).hexdigest(), h)
            self.assertNotIn(b'\r', b)
            self.assertEqual(
                b.decode().splitlines(),
                sorted(set(b.decode().splitlines())),
            )

    def test_referencias_exatas(self):
        avulsos = ler(ROOT / 'config/colecoes.json').get(
            'avulsos', {}
        )
        todos = {
            '/userdata/roms/' + x
            for x in set(self.jogos) | set(avulsos)
        }
        for k, v in self.listas.items():
            self.assertFalse(set(v) - todos, k)
        grupos = set().union(
            *(
                v
                for k, v in self.listas.items()
                if k.startswith('genero-')
            )
        )
        self.assertFalse(
            {'/userdata/roms/' + x for x in self.jogos} - grupos
        )

    def test_modos(self):
        listas = self.listas
        self.assertEqual(
            set(listas['coop']) & set(listas['versus']),
            set(listas['coop-e-versus']),
        )
        self.assertFalse(
            set(listas['jogadores-alternados'])
            & (set(listas['coop']) | set(listas['versus']))
        )
        for k, v in listas.items():
            if re.fullmatch(r'(coop|versus)-\d+x', k):
                self.assertTrue(
                    set(v) <= set(listas[k.split('-')[0]])
                )

    def test_fila_privada(self):
        for item in revisao.pendencias(ROOT):
            self.assertEqual(
                set(item),
                {'sistema', 'id', 'titulo', 'regiao', 'motivo'},
            )
            self.assertIn(item['sistema'], self.xml)

    def test_detecta_sucesso_incompleto(self):
        a = dict(
            sistema='Windows',
            assinatura='abc',
            sucesso=True,
            casos=['teste'],
            aprovados=['teste'],
        )
        b = dict(a, sistema='Linux')
        self.assertFalse(valida.comparar(a, b))
        for delta in [
            dict(sucesso=False),
            dict(assinatura='xyz'),
            dict(casos=[]),
            dict(aprovados=[]),
            dict(sistema='Windows'),
        ]:
            self.assertTrue(valida.comparar(a, {**b, **delta}))

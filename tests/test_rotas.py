# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia.
"""Exercita o caminho do menu até o comando, sem abrir jogos."""

import json
import sys
import tempfile
import unittest
from collections import Counter, defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [
    str(RAIZ / 'scripts'),
    str(RAIZ / 'system/configs/emulationstation'),
]
import arcade  # noqa: E402
import recompor  # noqa: E402
import retrodata_arcade as a  # noqa: E402


class Carga(unittest.TestCase):
    """Simula o layout instalado e saídas de erro da sessão."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=RAIZ)
        self.addCleanup(recompor.limpar_temporario, self.temp)
        self.base = Path(self.temp.name).resolve()
        (self.base / 'tmp').mkdir()
        self.rom = self.criar(
            'userdata/roms/fbneo/Jogo [1].zip', b'original'
        )
        self.criar('usr/share/batocera/batocera.version', b'44 2026')
        self.core = self.criar(
            'usr/lib/libretro/mame078plus_libretro.so', b'core'
        )
        self.info = self.criar(
            'usr/share/libretro/info/mame078plus_libretro.info',
            b'info',
        )
        self.args = [
            '-p1index',
            '0',
            '-system',
            'fbneo',
            '-systemname',
            'Arcade',
        ]
        self.rota = ['mame078plus', 'jogo', 'zip', None]
        self.mapa([['fbneo', 'jogo', 'zip', None], self.rota])

    def criar(self, rel, b):
        p = self.base / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b)
        self.addCleanup(p.unlink, missing_ok=True)
        return p

    def mapa(self, ops):
        m = {'versao': 44, 'rotas': {a.sha(self.rom): ops}}
        self.criar(a.ES + '/arcade-44.json', json.dumps(m).encode())

    def sessao(self):
        return a.sessao(self.base, self.rom, self.args)

    def test_info_ausente(self):
        """A biblioteca isolada não satisfaz o gerador 44."""
        self.info.unlink()
        with self.sessao() as cmd:
            self.assertNotIn('-core', cmd)

    def test_alternativa(self):
        """Sem FBNeo usa MAME e conserva controles e original."""
        with self.sessao() as cmd:
            p = Path(cmd[2])
            self.assertEqual(p.name, 'jogo.zip')
            self.assertEqual(p.read_bytes(), b'original')
            self.assertEqual(cmd[cmd.index('-system') + 1], 'mame')
            self.assertEqual(cmd[-1], 'mame078plus')
            self.assertIn('-p1index', cmd)
        self.assertFalse(p.exists())
        self.assertEqual(self.rom.read_bytes(), b'original')

    def test_alias(self):
        """Alias monta o ZIP com um doador e recusa sua alteração."""
        import zipfile

        fonte = self.rom.with_name('original.zip')
        with zipfile.ZipFile(fonte, 'w') as z:
            z.writestr('pasta/entrada', b'abc')
        self.rom = self.criar(
            'userdata/roms/fbneo/alias.7z', b'alias'
        )
        chave = a.sha(self.rom)
        dados = [
            'mame078plus',
            'jogo',
            [[fonte.name, a.sha(fonte)]],
            [['chip', 3, '352441c2', None]],
        ]
        mapa = {
            'versao': 44,
            'rotas': {chave: [self.rota]},
            'receitas': {chave: dados},
        }
        self.criar(
            a.ES + '/arcade-44.json', json.dumps(mapa).encode()
        )
        with self.sessao() as cmd:
            p = Path(cmd[2])
            self.assertEqual(p.name, 'jogo.zip')
            with zipfile.ZipFile(p) as z:
                self.assertEqual(z.read('chip'), b'abc')
        self.assertFalse(p.exists())
        fonte.write_bytes(b'divergente')
        with self.sessao() as cmd:
            self.assertNotIn('-core', cmd)

    def test_dependencia(self):
        """O pai só acompanha o clone com o mesmo conteúdo."""
        pai = self.criar('userdata/roms/fbneo/Pai.zip', b'pai')
        self.rota[3] = ['pai', pai.name, a.sha(pai)]
        self.mapa([self.rota])
        with self.sessao() as cmd:
            self.assertEqual(
                Path(cmd[2]).with_name('pai.zip').read_bytes(), b'pai'
            )
        pai.write_bytes(b'outra')
        with self.sessao() as cmd:
            self.assertEqual(cmd[2], str(self.rom))

    def test_sem_prova(self):
        """Mapa obsoleto ou nome indevido não controla o processo."""
        self.rota[1] = '../erro'
        self.mapa([self.rota])
        with self.sessao() as cmd:
            self.assertNotIn('-core', cmd)
        self.rom.write_bytes(b'outro')
        with self.sessao() as cmd:
            self.assertEqual(cmd[2], str(self.rom))
        self.args.extend(['-rom', 'outra'])
        with self.assertRaises(ValueError), self.sessao():
            self.fail('comando ambíguo')

    def test_multiconjunto(self):
        """CRC único não cobre repetição nem desempata máquinas."""
        xml = (
            '<game name="a"><rom name="x" size="1" crc="01"/>'
            '<rom name="y" size="1" crc="01"/></game>'
        )
        idx = arcade.indice_rotas(ET.fromstring('<d>' + xml + '</d>'))
        item = ('i', 1, '01')
        self.assertIsNone(arcade.escolher([item], idx))
        self.assertEqual(
            arcade.escolher([item, ('j', 1, '01')], idx)[0], 'a'
        )
        idx[(1, '01')] *= 2
        self.assertIsNone(arcade.escolher([item, item], idx))

    def test_pai_completo(self):
        """Um nome de pai sem os bytes não autoriza split."""
        chips = Counter({(1, '01'): 1})
        outros = Counter({(1, '02'): 1})
        splits = {
            'fbneo': {(1, '01'): [('a', 'b', chips, chips + outros)]}
        }
        fontes = defaultdict(list)
        mapa = {}
        for c in [chips, outros]:
            fontes['fbneo', 'b'] = [('nome', 'sha', c)]
            arcade.completar(
                {'a': ('hash', chips)}, splits, fontes, mapa, {}
            )
            self.assertEqual(bool(mapa), c == outros)

    def test_overlay(self):
        """O comando do frontend aponta para o script distribuído."""
        base = RAIZ / 'system/configs/emulationstation'
        xml = ET.parse(base / 'es_systems_retrodata_arcade.cfg')
        self.assertEqual(xml.findtext('system/name'), 'fbneo')
        cmd = xml.findtext('system/command').split()
        self.assertEqual(cmd[3], '/' + a.ES + '/retrodata_arcade.py')
        self.assertEqual(cmd.count('%ROM%'), 1)
        self.assertTrue((base / 'arcade-44.json').is_file())

    def test_diagnostico_sem_execucao(self):
        """Percorre o catálogo com um caso atendido e um ausente."""
        import io
        from contextlib import redirect_stdout
        from unittest.mock import patch

        self.criar(
            'userdata/roms/fbneo/gamelist.xml',
            b'<gameList><game><path>./Jogo [1].zip</path></game>'
            b'<game><path>./ausente.zip</path></game></gameList>',
        )
        captura = io.StringIO()
        with patch.object(a.subprocess, 'run') as executar:
            with redirect_stdout(captura):
                self.assertEqual(a.verificar(self.base), 3)
            executar.assert_not_called()
        linhas = captura.getvalue().splitlines()
        self.assertEqual(json.loads(linhas[0])['rota'], 'mame078plus')
        self.assertIsNone(json.loads(linhas[1])['rota'])
        self.assertEqual(list((self.base / 'tmp').iterdir()), [])

# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia.
"""Coleções em bibliotecas isoladas."""

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import colecoes as c  # noqa: E402
import restaurar  # noqa: E402
import scraper  # noqa: E402


class Colecoes(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(tmp.cleanup)
        self.r = Path(tmp.name).resolve()
        self.p = self.r / c.PASTA
        self.p.mkdir(parents=True)
        (self.r / 'config').mkdir()
        (self.r / 'roms/fbneo').mkdir(parents=True)
        self.xml = self.r / 'roms/fbneo/gamelist.xml'
        self.rom = self.xml.parent / 'Jogo É.zip'
        self.rom.write_bytes(b'cartucho')
        self.xml.write_bytes(
            """<gameList>
        <game id="8"><path>./Jogo É.zip</path><name>Jogo É</name>
        <genre>Briga de rua, Brawler</genre>
        <players>1-6</players></game></gameList>""".encode()
        )
        self.cfg = dict(
            versao=1, edicoes={}, coop=['teste'], versus=[]
        )
        self.np = {'teste': '4P sim'}
        for arq, obj in [
            ('config/colecoes.json', self.cfg),
            ('config/jogadores-arcade.json', dict(jogadores=self.np)),
            (
                c.ES + 'arcade-44.json',
                dict(
                    rotas={
                        hashlib.sha256(b'cartucho').hexdigest(): [
                            ['fbneo', 'teste']
                        ]
                    }
                ),
            ),
        ]:
            (self.r / arq).write_text(
                json.dumps(obj), encoding='utf8'
            )

    def analisar(self, j, regra=None, romset=''):
        return c.analisar(
            {'path': './T.zip', '@id': '1', **j},
            regra or {},
            romset,
            self.cfg,
            self.np,
        )

    def test_sinonimos(self):
        for g in [
            "Beat 'em up",
            'Beat’em up',
            'Beat-em-up',
            'Briga de Rua',
            'Brawler',
        ]:
            self.assertEqual(c.generos(g), {'beat-em-up'})
        self.assertNotIn('beat-em-up', c.generos('Luta / Versus'))

    def test_sem_modo(self):
        for modo in [
            'Multijogador local',
            'Multijogador em tela dividida',
            'Modo Cocktail',
            '',
        ]:
            self.assertEqual(
                self.analisar(dict(mode=modo, players='1-4'))[1], {}
            )

    def test_dois_modos(self):
        regra = dict(id='1', coop=[2], versus=[2, 4])
        ms = self.analisar({}, regra)[1]
        self.assertEqual(ms, dict(coop=[2], versus=[2, 4]))

    def test_alternados(self):
        self.np['teste'] = '2P alt'
        self.assertFalse(
            self.analisar(
                dict(mode='Multijogador cooperativo', players='1-2'),
                {},
                'teste',
            )[1]
        )

    def test_faixas(self):
        self.np['teste'] = '8P alt / 2P sim'
        self.assertEqual(
            self.analisar(dict(players='1-8'), {}, 'teste')[1],
            dict(coop=[2]),
        )

    def test_contagem_ambigua(self):
        j = dict(mode='Multijogador cooperativo', players='1-4')
        self.assertEqual(self.analisar(j)[1], {'coop': []})
        self.assertEqual(
            self.analisar(
                dict(
                    genre='Luta / Versus',
                    mode=j['mode'],
                    players='1-2',
                )
            )[1],
            {'versus': [2]},
        )

    def test_recusa(self):
        for q in [[1], [2, 2], [0], ['2'], [True], [65]]:
            with self.assertRaises(ValueError):
                self.analisar({}, dict(id='1', coop=q, versus=[]))
        with self.assertRaises(ValueError):
            self.analisar({}, dict(id='0', coop=[2], versus=[]))

    def test_caminho_exato(self):
        for nome in ['jogo é.zip', '../Jogo É.zip', 'ausente.zip']:
            self.xml.write_text(
                f'<gameList><game><path>./{nome}</path><name>X</name></game></gameList>',
                encoding='utf8',
            )
            with self.assertRaises(ValueError):
                c.executar(self.r, True)

    def test_reversao(self):
        antes = self.xml.read_bytes()
        listas = self.p / 'custom-coop.cfg'
        listas.write_bytes(b'\r\n')
        c.executar(self.r)
        self.assertEqual(listas.read_bytes(), b'\r\n')
        lote = c.executar(self.r, True)
        self.assertEqual(
            listas.read_bytes(),
            '/userdata/roms/fbneo/Jogo É.zip\n'.encode(),
        )
        self.assertTrue((self.p / 'custom-coop-4x.cfg').exists())
        self.assertFalse((self.p / 'custom-coop-6x.cfg').exists())
        self.assertIsNone(c.executar(self.r, True))
        restaurar.restaurar(self.r, lote.name, True)
        self.assertEqual(list(self.p.iterdir()), [listas])
        self.assertEqual(listas.read_bytes(), b'\r\n')
        self.assertEqual(self.xml.read_bytes(), antes)
        self.assertEqual(self.rom.read_bytes(), b'cartucho')

    def test_edicao_manual(self):
        p = self.p / 'custom-coop.cfg'
        p.write_bytes(b'manual')
        with self.assertRaises(ValueError):
            c.executar(self.r, True)
        p.write_bytes(b'')
        c.executar(self.r, True)
        p.write_bytes(b'manual')
        with self.assertRaises(ValueError):
            c.executar(self.r, True)
        self.assertEqual(p.read_bytes(), b'manual')

    def test_fonte_alterada(self):
        listas, _, leituras = c.carregar(self.r)
        self.xml.write_bytes(b'<gameList/>')
        with self.assertRaises(ValueError):
            c.publicar(self.r, c.montar(self.r, listas), leituras)
        self.assertFalse(list(self.p.iterdir()))

    def test_indicio_alternado(self):
        self.np['base'] = '2P alt'
        regra = dict(id='1', referencia_alternada='base')
        self.assertTrue(self.analisar({}, regra)[4])
        self.assertFalse(self.analisar({}, regra, 'teste')[4])
        self.assertTrue(
            self.analisar({}, dict(id='1', alternado=True))[4]
        )

    def test_avulso(self):
        pasta = self.r / 'roms/snes'
        pasta.mkdir()
        p = pasta / 'Resgate.smc'
        p.write_bytes(b'rom')
        xml = pasta / 'gamelist.xml'
        xml.write_bytes(b'<gameList/>')
        self.cfg['avulsos'] = {
            'snes/Resgate.smc': dict(
                nome='Resgate',
                id='',
                generos=['tiro'],
                individual=True,
                fonte='manual',
                sha256=hashlib.sha256(b'rom').hexdigest(),
            )
        }
        (self.r / 'config/colecoes.json').write_text(
            json.dumps(self.cfg)
        )
        self.assertEqual(len(c.carregar(self.r)[1]), 2)
        p.write_bytes(b'alterado')
        with self.assertRaises(ValueError):
            c.carregar(self.r)
        (pasta / 'Resgate.7z').write_bytes(b'arquivo')
        xml.write_bytes(
            b'<gameList><game><path>./Resgate.7z</path><name>Resgate</name></game></gameList>'
        )
        self.assertEqual(len(c.carregar(self.r)[1]), 2)

    def test_menu(self):
        for opcao in ['6', '7']:
            with (
                patch('builtins.input', return_value=opcao),
                patch.object(c, 'executar') as executar,
            ):
                self.assertIsNone(scraper.menu(self.r))
                executar.assert_called_once_with(self.r, opcao == '7')

    def test_escopo(self):
        for rel in [
            '../custom-coop.cfg',
            'system/custom-t.cfg',
            c.PASTA + 'outra.cfg',
            c.PASTA + 'custom-a.cfg/../custom-a.cfg',
        ]:
            self.assertFalse(restaurar.colecao(rel))

    def test_towerfall_tartarugas(self):
        cfg = json.loads((ROOT / 'config/colecoes.json').read_bytes())
        for ident, coop, versus in [
            ('348074', [2], [2, 3, 4]),
            ('502175', [2, 3, 4, 5, 6], []),
        ]:
            (reg,) = [
                r
                for k, r in cfg['edicoes'].items()
                if k.startswith('windows/') and r['id'] == ident
            ]
            self.assertEqual(
                (reg['coop'], reg['versus']), (coop, versus)
            )

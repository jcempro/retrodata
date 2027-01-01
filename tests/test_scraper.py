# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia.
"""Contratos do coletor, da entrada e da publicação reversível."""

import hashlib
import io
import json
import sys
import tempfile
import unittest
import zlib
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import scraper  # noqa: E402
from catalogo import Catalogo  # noqa: E402

try:
    import coleta
    from PIL import Image
except ModuleNotFoundError as e:
    if e.name not in {'scrapy', 'PIL'}:
        raise
    coleta = None


@unittest.skipUnless(
    coleta, 'execute no ambiente de scripts/scraper.py'
)
class Scraper(unittest.TestCase):
    def test_cache_pip_corrompido(self):
        p = self.r / scraper.PIP
        p.write_bytes(b'incompleto')
        novo = b'conteudo verificado'
        with (
            patch.object(
                scraper, 'SHA', hashlib.sha256(novo).hexdigest()
            ),
            patch('urllib.request.urlopen') as baixar,
        ):
            baixar.return_value = io.BytesIO(b'errado')
            with self.assertRaises(ValueError):
                scraper.wheel(p)
            self.assertEqual(p.read_bytes(), b'incompleto')
            baixar.return_value = io.BytesIO(novo)
            self.assertEqual(scraper.wheel(p).read_bytes(), novo)
            self.assertEqual(scraper.wheel(p).read_bytes(), novo)
            self.assertEqual(baixar.call_count, 2)

    def test_ambiente_invalido(self):
        py = self.r / 'python'
        self.assertFalse(scraper.ambiente_privado(py))
        py.touch()
        with patch('subprocess.run', side_effect=OSError):
            self.assertFalse(scraper.ambiente_privado(py))

    def setUp(self):
        d = tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(d.cleanup)
        self.r = Path(d.name).resolve()
        self.p = self.r / 'roms/n64'
        self.a = (
            self.r / '.retrodata-local/entrada/n64/.scraper-teste'
        )
        self.cfg = coleta.configurar(ROOT)
        (self.r / 'config').mkdir()
        (self.r / 'config/scraper.json').write_text(
            json.dumps(self.cfg)
        )
        for p in [self.p, self.a]:
            (p / 'media/image').mkdir(parents=True)
        self.xml = self.p / 'gamelist.xml'
        self.original = (
            b'<gameList><game id="7"><path>./j.7z</path>'
            b'<name>Jogo [7]</name><region>us</region></game>'
            b'<game id="8"><path>./b.7z</path><name>Outro</name>'
            b'</game></gameList>'
        )
        self.xml.write_bytes(self.original)
        self.j = Catalogo(self.original).games[0]
        for n in ['j.7z', 'b.7z']:
            (self.p / n).write_bytes(b'abc')
        f = io.BytesIO()
        Image.new('RGB', (2, 2)).save(f, 'PNG')
        self.b = f.getvalue()
        self.h = hashlib.sha256(self.b).hexdigest()
        self.arq = self.a / 'media/image/capa.png'
        self.arq.write_bytes(self.b)
        self.item = dict(
            entrada='./media/image/capa.png',
            campo='thumbnail',
            jogo='./j.7z',
            sha256=self.h,
        )

    def rodar(self, *itens):
        return coleta.processar(
            self.r,
            'n64',
            self.cfg,
            self.a,
            self.original,
            list(itens),
            True,
        )

    def test_publicacao_unica(self):
        saida, total = self.rodar(
            self.item, dict(self.item, jogo='./b.7z')
        )
        self.assertEqual(total, 3)
        self.assertEqual(saida[0]['caminho'], saida[1]['caminho'])
        self.assertEqual(len(list(self.p.rglob('*.png'))), 1)
        self.assertEqual(len(list(self.p.rglob('*.sha256'))), 1)
        self.assertEqual((self.p / 'j.7z').read_bytes(), b'abc')

    def test_ativo_em_outra_pasta(self):
        outro = self.p / 'media/fanart/outra.png'
        outro.parent.mkdir()
        outro.write_bytes(self.b)
        self.original = self.original.replace(
            b'<name>Outro</name>',
            b'<name>Outro</name><fanart>./media/fanart/outra.png</fanart>',
        )
        self.xml.write_bytes(self.original)
        saida, total = self.rodar(self.item)
        self.assertEqual(total, 1)
        self.assertEqual(
            saida[0]['caminho'], './media/fanart/outra.png'
        )
        self.assertFalse(list((self.p / 'media/image').iterdir()))

    def test_historico(self):
        (self.p / 'media/image/sem-dono.png').write_bytes(self.b)
        with self.assertRaises(ValueError):
            self.rodar(self.item)
        self.assertEqual(self.xml.read_bytes(), self.original)

    def test_conflito_caixa(self):
        alvo = (
            self.p
            / 'media/image'
            / ('jogo [7]-' + self.h[-12:] + '.png')
        )
        alvo.write_bytes(b'anterior')
        with self.assertRaises(ValueError):
            self.rodar(self.item)
        self.assertEqual(alvo.read_bytes(), b'anterior')

    def test_hash_divergente(self):
        self.arq.write_bytes(self.b + b'falha')
        with self.assertRaises(ValueError):
            self.rodar(self.item)

    def test_campo_ocupado(self):
        self.original = self.original.replace(
            b'<region>', b'<thumbnail>anterior</thumbnail><region>'
        )
        self.xml.write_bytes(self.original)
        with self.assertRaises(ValueError):
            self.rodar(self.item)
        self.assertFalse(list(self.p.rglob('*.png')))

    def test_edicao_concorrente(self):
        self.xml.write_bytes(self.original + b' ')
        with self.assertRaises(ValueError):
            self.rodar(self.item)

    def test_ajuste(self):
        a = dict(
            sistema='n64',
            caminho='./j.7z',
            id='7',
            sha256='0' * 64,
            nome='Nome [7]',
            regiao='br',
        )
        self.cfg['ajustes'] = [a]
        with self.assertRaises(ValueError):
            self.rodar(self.item)
        a['sha256'] = hashlib.sha256(b'abc').hexdigest()
        self.rodar(self.item)
        j = Catalogo(self.xml.read_bytes()).games[0]
        self.assertEqual(
            (j['name'], j['region'], j['path']),
            ('Nome [7]', 'br', './j.7z'),
        )
        self.assertIn(
            'Nome [7]-' + self.h[-12:].upper(), j['thumbnail']
        )

    def test_nao_confunde_id(self):
        self.j['name'] = 'Jogo [8]'
        self.assertFalse(coleta.escolhas(self.j, self.cfg))

    def test_mercado(self):
        self.j.update(region='eu,us', name='Jogo (BR)')
        self.assertEqual(
            [c for c, _ in coleta.escolhas(self.j, self.cfg)],
            ['us', 'eu'],
        )
        self.j.update(region='eu', name='Jogo (USA)')
        self.assertFalse(coleta.escolhas(self.j, self.cfg))

    def test_arquivo_falso(self):
        for b in [b'html', self.b[:20], self.b]:
            sha = hashlib.sha1(
                b'blob ' + str(len(b)).encode() + b'\0' + b
            ).hexdigest()
            with self.assertRaises((ValueError, OSError)):
                coleta.validar(
                    b,
                    dict(
                        size=len(b),
                        sha=sha if b != self.b else '0' * 40,
                    ),
                )

    def test_indice(self):
        item = {
            'type': 'blob',
            'path': 'Named_Boxarts/Jogo (USA).png',
            'size': 25,
            'sha': '1' * 40,
        }
        registrados = coleta.indice(
            dict(
                truncated=False,
                tree=[
                    item,
                    dict(
                        item,
                        path=item['path'].replace('Jogo', 'JOGO'),
                    ),
                ],
            )
        )
        self.assertEqual(list(registrados.values()), [None])
        with self.assertRaises(ValueError):
            coleta.indice(dict(truncated=True, tree=[]))

    def test_acesso(self):
        self.cfg['comando'] = 'ignorado'
        (self.r / 'config/scraper.json').write_text(
            json.dumps(self.cfg)
        )
        with self.assertRaises(ValueError):
            coleta.configurar(self.r)
        with self.assertRaises(ValueError):
            coleta.organizar(self.r, 'fbneo', True)

    def test_normalizador(self):
        with (
            patch.object(coleta.shutil, 'which', return_value='pwsh'),
            patch.object(coleta.subprocess, 'run') as run,
        ):
            coleta.organizar(self.r, 'n64', True)
            self.assertEqual(
                [a.args[0][-3] for a in run.call_args_list],
                ['-VerifyOnly', '-Fix'],
            )

    def test_gatilho(self):
        primeira = scraper.gatilho(self.r, ['n64'])
        self.assertEqual(primeira, scraper.gatilho(self.r, ['n64']))
        self.xml.write_bytes(self.original + b' ')
        self.assertNotEqual(
            primeira, scraper.gatilho(self.r, ['n64'])
        )

    def test_menu(self):
        for entradas, saidas in [
            (['', ''], []),
            (['1', '1'], ['--sistema', 'n64']),
            (['2', '2'], ['--sistema', 'nes', '--aplicar']),
            (['3', '0'], ['--aplicar', '--observar']),
            (['0'], None),
            (['5'], ['--preparar']),
        ]:
            with patch('builtins.input', side_effect=entradas):
                self.assertEqual(scraper.menu(self.r), saidas)
        with patch('builtins.input', side_effect=['4', '../x']):
            with self.assertRaises(ValueError):
                scraper.menu(self.r)

    def test_observador(self):
        args = [
            'scraper.py',
            '--observar',
            '--aplicar',
            '--sistema',
            'n64',
        ]
        with (
            patch.object(sys, 'argv', args),
            patch.object(
                scraper.subprocess, 'call', return_value=0
            ) as chamada,
            patch.object(
                scraper.time,
                'sleep',
                side_effect=[None, None, KeyboardInterrupt],
            ),
        ):
            with self.assertRaises(KeyboardInterrupt):
                scraper.observar(self.r, ['python', 'coleta.py'])
            chamada.assert_called_once()

    def test_controle_ocupado(self):
        nome = 'Jogo [7]-' + self.h[-12:].upper() + '.png.sha256'
        p = self.p / 'media/image' / nome
        p.write_bytes(b'antigo')
        with self.assertRaises(ValueError):
            self.rodar(self.item)
        self.assertEqual(p.read_bytes(), b'antigo')
        self.assertEqual(self.xml.read_bytes(), self.original)

    def test_titulo_invalido(self):
        self.original = self.original.replace(
            b'Jogo [7]', b'CON.A:B [7]'
        )
        self.xml.write_bytes(self.original)
        itens, _ = self.rodar(self.item)
        self.assertIn('/_CON.A-B [7]-', itens[0]['caminho'])

    def test_cartucho(self):
        p = self.p / 'exemplo.sfc'
        b = bytearray(32768)
        b[0x7FC0 + 21] = 32
        b[0x7FC0 + 25] = 1
        b[0x7FC0 + 61] = 128
        soma = sum(b) + 510
        b[0x7FDC:0x7FE0] = (65535 - soma).to_bytes(
            2, 'little'
        ) + soma.to_bytes(2, 'little')
        p.write_bytes(b)
        j = {
            '@id': '1',
            'hash': f'{zlib.crc32(b):08x}',
            'md5': hashlib.md5(b).hexdigest(),
        }
        self.assertEqual(coleta.regiao_snes(p, j), 'us')
        j['hash'] = '00000000'
        self.assertIsNone(coleta.regiao_snes(p, j))

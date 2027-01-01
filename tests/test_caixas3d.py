# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia.
"""Fontes offline, sem dados de usuário ou segredos."""

import hashlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import caixas3d as cx  # noqa: E402
import screenscraper as ss  # noqa: E402

try:
    import coleta
    from PIL import Image
except ModuleNotFoundError as e:
    if e.name not in {'scrapy', 'PIL'}:
        raise
    coleta = None


class Fontes(unittest.TestCase):
    def test_mercados(self):
        idx = cx.por_nome(
            {'Jogo (Japan, USA).png': 1, 'Jogo (USA).png': 2}
        )
        self.assertIsNone(idx['jogo (usa).png'])
        self.assertEqual(idx['jogo (japan).png'], 1)
        self.assertNotIn('jogo (europe).png', idx)

    def test_edicao(self):
        idx = cx.por_nome({'Jogo (USA) (Rev 2).png': 1})
        self.assertNotIn('jogo (usa).png', idx)

    def test_serial_psx(self):
        b = b'[{"name":"Jogo (USA)","codes":["SLUS-12345"]}]'
        idx = cx.por_serial(cx.PSX, b, {'SLUS-12345.png': 1})
        self.assertEqual(idx['jogo (usa).png'], 1)
        self.assertFalse(
            cx.por_serial(cx.PSX, b.replace(b'USA', b'Japan'), {})
        )

    def test_serial_ps2(self):
        b = b'SLUS-12345:\n  name: "Jogo"\n  region: "NTSC-U"\n'
        f = {'SLUS-12345.png': 1}
        k = 'jogo (usa).png'
        self.assertEqual(cx.por_serial(cx.PS2, b, f)[k], 1)
        self.assertIsNone(
            cx.por_serial(cx.PS2, b, f, {'SLUS-12345'})[k]
        )
        self.assertIsNone(
            cx.por_serial(
                cx.PS2, b + b.replace(b'12345', b'12346'), f
            )[k]
        )
        self.assertFalse(
            cx.por_serial(
                cx.PS2, b.replace(b'NTSC-U', b'NTSC-Unk'), f
            )
        )

    def test_truncado(self):
        with self.assertRaises(ValueError):
            cx.reduzir(b'{"truncated":true}')

    def test_compacto(self):
        b = (
            b'{"truncated":false,"tree":[{"type":"blob",'
            b'"path":"a.png","size":13,"sha":"f"}]}'
        )
        self.assertEqual(cx.reduzir(b), b'[["a.png",13,"f"]]')


@unittest.skipUnless(coleta, 'Use o ambiente do scraper')
class Alternativas(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(d.cleanup)
        self.r = Path(d.name).resolve()
        self.area = self.r / '.retrodata-local/entrada/n64/teste'
        self.area.mkdir(parents=True)
        self.cfg = coleta.configurar(ROOT)
        self.s = ss.Cliente()
        self.s.acesso = {}
        self.c = cx.Publicas(
            self.r,
            'n64',
            coleta.REPOS['n64'],
            self.cfg,
            False,
            coleta.validar,
        )
        self.b = (
            b'<gameList><game id="1"><path>./a.7z</path>'
            b'<name>Jogo</name><region>us</region>'
            b'</game></gameList>'
        )
        self.j = coleta.Catalogo(self.b).games[0]
        self.e = dict(
            cfg=self.cfg,
            area=self.area,
            sistema='n64',
            jogos=[self.j],
            aliases={},
            conteudos={},
            itens=[],
        )
        f = io.BytesIO()
        Image.new('RGB', (7, 4)).save(f, 'PNG')
        self.img = f.getvalue()
        obj = (
            b'blob ' + str(len(self.img)).encode() + b'\0' + self.img
        )
        self.obj = dict(
            size=len(self.img),
            path='Nome (USA).png',
            sha=hashlib.sha1(obj, usedforsecurity=False).hexdigest(),
        )
        self.c.indices[cx.JUSTME] = {'jogo (usa).png': self.obj}
        self.c.obter = Mock(return_value=self.img)

    def coletar(self):
        coleta.preferir_caixas(self.e, self.s, self.c)
        return self.e['itens']

    def test_sem_conta_e_sem_duplicar(self):
        itens = self.coletar()
        self.assertEqual(len(itens), 2)
        self.assertEqual(len(list(self.area.rglob('*.png'))), 1)
        p = self.r / 'roms/n64'
        (p / 'media/image').mkdir(parents=True)
        (p / 'a.7z').write_bytes(b'jogo')
        xml = p / 'gamelist.xml'
        xml.write_bytes(self.b)
        saida, _ = coleta.processar(
            self.r, 'n64', self.cfg, self.area, self.b, itens, True
        )
        self.assertEqual(saida[0]['caminho'], saida[1]['caminho'])
        self.assertEqual(len(list(p.rglob('*.png'))), 1)
        self.assertEqual(len(list(p.rglob('*.sha256'))), 1)
        self.e.update(
            jogos=coleta.Catalogo(xml.read_bytes()).games,
            itens=[],
            conteudos={},
        )
        self.assertFalse(self.coletar())
        self.c.obter.assert_called_once()

    def test_preservar(self):
        self.j['boxart'] = 'capa anterior'
        self.assertEqual(
            [i['campo'] for i in self.coletar()], ['thumbnail']
        )

    def test_ss_mantido(self):
        self.s.acesso = {'devid': 'teste'}
        self.s.opcoes = Mock(return_value=[('box-3D', 'us', '')])
        self.s.imagem = Mock(return_value=self.img)
        self.assertEqual(self.coletar()[0]['fonte'], 'ScreenScraper')
        self.c.obter.assert_not_called()

    def test_3d_antes_de_plana(self):
        self.s.acesso = {'devid': 'teste'}
        self.s.opcoes = Mock(return_value=[('box-2D', 'us', '')])
        self.s.imagem = Mock()
        self.assertEqual(self.coletar()[0]['fonte'], cx.JUSTME)
        self.s.imagem.assert_not_called()

    def test_recuo_2d(self):
        self.c.obter.side_effect = OSError()
        self.s.acesso = {'devid': 'teste'}
        self.s.opcoes = Mock(return_value=[('box-2D', 'us', '')])
        self.s.imagem = Mock(return_value=self.img)
        self.assertEqual(self.coletar()[0]['tipo'], 'box-2D')
        self.assertEqual(self.c.obter.call_count, 2)

    def test_espelho(self):
        self.c.obter.side_effect = [b'invalida', self.img]
        self.assertEqual(self.coletar()[0]['tipo'], 'box-3D')
        self.assertEqual(self.c.obter.call_count, 2)
        self.assertNotIn('?', self.c.obter.call_args.args[0])

    def test_cache(self):
        h = hashlib.sha256(self.img).hexdigest()
        self.c.indice(['url'], h)
        self.c.atualizar = True
        self.c.obter.side_effect = OSError()
        self.assertEqual(self.c.indice(['url'], h), self.img)
        (self.r / 'caixas3d' / h).write_bytes(b'falsa')
        with self.assertRaises(ValueError):
            self.c.indice(['url'], h)

    def test_fonte_indisponivel(self):
        self.c.sistema = 'psx'
        self.c.indices = {}
        self.c.carregar = Mock(
            side_effect=[OSError(), {'jogo (usa).png': self.obj}]
        )
        self.assertEqual(self.coletar()[0]['fonte'], cx.PSX)

    def test_sem_mercado(self):
        self.j.pop('region')
        self.assertFalse(self.coletar())
        self.c.obter.assert_not_called()

    def test_ultimo_provedor(self):
        spider = coleta.Capas(
            caixas_prontas=True,
            esperados=3,
            ausentes=[],
            avisos_3d=[],
        )
        grupo = [dict(jogo='./b', campo='thumbnail')]
        spider.falha(
            SimpleNamespace(
                request=SimpleNamespace(cb_kwargs={'grupo': grupo})
            )
        )
        self.assertEqual(spider.esperados, 2)
        self.assertTrue(spider.avisos_3d)

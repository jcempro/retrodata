# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia.
"""Respostas sintéticas sem rede, segredos ou ROMs."""

import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import screenscraper as ss  # noqa: E402

try:
    import coleta
    from PIL import Image
except ModuleNotFoundError as e:
    if e.name not in {'scrapy', 'PIL'}:
        raise
    coleta = None

FICHA = (
    b'<Data><jeu id="7"><systeme id="14"/><medias>'
    b'<media type="box-2D" region="us"/>'
    b'<media type="box-3D" region="jp"/>'
    b'<media type="box-3D" region="us"/>'
    b'</medias></jeu></Data>'
)


@unittest.skipUnless(coleta, 'Use o ambiente do scraper')
class Fontes(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(d.cleanup)
        self.r = Path(d.name).resolve()
        self.p = self.r / 'roms/n64'
        (self.p / 'media/image').mkdir(parents=True)
        (self.p / 'j.7z').write_bytes(b'abc')
        self.xml = self.p / 'gamelist.xml'
        self.b = (
            b'<gameList><game id="7"><path>./j.7z</path>'
            b'<name>Jogo [7]</name><region>us</region>'
            b'</game></gameList>'
        )
        self.xml.write_bytes(self.b)
        self.cfg = coleta.configurar(ROOT)
        self.a = self.r / '.retrodata-local/entrada/n64/.tmp'
        self.a.mkdir(parents=True)
        self.j = coleta.Catalogo(self.b).games[0]
        self.estado = dict(
            jogos=[self.j],
            aliases={},
            cfg=self.cfg,
            area=self.a,
            sistema='n64',
            itens=[],
            conteudos={},
        )
        self.c = ss.Cliente()
        self.c.acesso = {'devid': 'exemplo', 'devpassword': 'segredo'}
        f = io.BytesIO()
        Image.new('RGB', (2, 3)).save(f, 'PNG')
        self.img = f.getvalue()

    def simular(self, *dados):
        with patch.object(
            self.c, 'ler', side_effect=[FICHA, *dados]
        ) as ler:
            coleta.preferir_caixas(self.estado, self.c)
            return ler

    def test_3d_prioritaria_e_deduplicada(self):
        chamadas = self.simular(self.img)
        self.assertEqual(
            chamadas.call_args.args[1]['media'], 'box-3D(us)'
        )
        itens = self.estado['itens']
        self.assertEqual(len(itens), 2)
        self.assertNotIn('segredo', json.dumps(itens))
        self.assertEqual(len(self.estado['conteudos']), 1)
        saida, _ = coleta.processar(
            self.r, 'n64', self.cfg, self.a, self.b, itens, True
        )
        cat = coleta.Catalogo(self.xml.read_bytes()).games[0]
        self.assertEqual(cat['thumbnail'], cat['boxart'])
        self.assertEqual(len(saida), 2)
        self.assertEqual(len(list(self.p.rglob('*.sha256'))), 1)
        self.assertEqual(len(list(self.p.rglob('*.png'))), 1)

    def test_2d_quando_imagem_invalida(self):
        self.simular(b'html', self.img)
        self.assertEqual(
            [i['tipo'] for i in self.estado['itens']], ['box-2D']
        )

    def test_preserva_ocupado(self):
        self.j['thumbnail'] = './media/image/existente.png'
        self.simular(self.img)
        self.assertEqual(
            [i['campo'] for i in self.estado['itens']], ['boxart']
        )
        self.j['boxart'] = 'ocupada'
        self.assertFalse(self.simular().called)

    def test_id_mercado_e_sistema(self):
        for s, i, m in [
            ('nes', '7', 'us'),
            ('n64', '8', 'us'),
            ('n64', '7', 'br'),
        ]:
            self.assertFalse(list(ss.candidatos(FICHA, s, i, [m])))
        with self.assertRaises(ValueError):
            list(
                ss.candidatos(
                    b'<!DOCTYPE x>' + FICHA, 'n64', '7', ['us']
                )
            )

    def test_sem_acesso(self):
        with patch.dict(os.environ, {}, clear=True):
            cliente = ss.Cliente()
            with patch.object(cliente.http, 'open') as op:
                coleta.preferir_caixas(self.estado, cliente)
                op.assert_not_called()
        self.assertFalse(self.estado['itens'])

    def test_md5_incorreto(self):
        with patch.object(
            self.c,
            'ler',
            side_effect=[
                FICHA.replace(b'<media ', b'<media md5="ffff" '),
                self.img,
                self.img,
            ],
        ):
            self.assertFalse(list(self.c.capas('n64', '7', ['us'])))

    def test_limite_sem_expor_senha(self):
        erro = urllib.error.HTTPError(
            'segredo', 429, 'cota', {}, None
        )
        with patch.object(
            self.c.http, 'open', side_effect=erro
        ) as op:
            for _ in range(2):
                self.assertFalse(
                    list(self.c.capas('n64', '7', ['us']))
                )
            op.assert_called_once()
        self.assertNotIn('segredo', self.c.estado)
        self.assertIn('429', self.c.estado)

    def test_pipeline_scrapy_sem_rede(self):
        # Isola o reator dos demais testes.
        import subprocess

        codigo = """
import sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,'scripts')
import coleta
import screenscraper as ss
with patch.object(ss,'credenciais',return_value={'devid':'teste'}), \\
     patch.object(ss.Cliente,'ler',side_effect=[bytes.fromhex(sys.argv[2]),bytes.fromhex(sys.argv[3])]):
    sys.exit(coleta.executar(Path(sys.argv[1]),coleta.configurar(Path.cwd()),['n64'],True,False))
"""
        r = subprocess.run(
            [
                sys.executable,
                '-B',
                '-I',
                '-c',
                codigo,
                str(self.r),
                FICHA.hex(),
                self.img.hex(),
            ],
            cwd=ROOT,
            timeout=45,
            capture_output=True,
        )
        self.assertEqual(r.returncode, 0, r.stderr[-600:])
        rel = json.loads(
            (
                self.r / '.retrodata-local/scraper-n64.json'
            ).read_bytes()
        )
        self.assertEqual(len(rel['coletados']), 2)
        self.assertTrue(
            all(i['tipo'] == 'box-3D' for i in rel['coletados'])
        )

    def test_credenciais_opcionais(self):
        with (
            patch.dict(os.environ, {}, clear=True),
            patch.object(sys.stdin, 'isatty', return_value=True),
            patch.object(
                ss.getpass,
                'getpass',
                side_effect=['app', 'senha', ''],
            ),
        ):
            ss.informar()
            self.assertEqual(
                ss.credenciais(),
                dict(devid='app', devpassword='senha'),
            )

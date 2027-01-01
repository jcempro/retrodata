# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia.
"""7-Zip de verdade, só em dados artificiais."""

import hashlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import arcade  # noqa: E402
import psx_ccd  # noqa: E402
import recompor  # noqa: E402


class Arquivos(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(temp.cleanup)
        self.raiz = Path(temp.name).resolve()
        self.arq = self.raiz / 'Ação [1].7z'

    def criar(self, dados):
        for nome, b in dados.items():
            (self.raiz / nome).write_bytes(b)
        subprocess.run(
            [
                arcade.executavel7(),
                'a',
                '-t7z',
                '-spd',
                '--',
                self.arq.name,
                *dados,
            ],
            cwd=self.raiz,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=30,
            check=True,
        )

    def test_cp2(self):
        dados = b'CP2\x00' + bytes(range(256))
        self.criar({'Jogo [BR].cp2': dados})
        chave = hashlib.sha256(dados).hexdigest()
        self.assertEqual(
            recompor.duplicata(
                self.arq, {chave: 'direta'}, arcade.listar7
            ),
            'direta',
        )

    def test_clonecd(self):
        dados = {
            'Disco É.ccd': b'[CloneCD]\nVersion=3\n',
            'Disco É.img': b'a' * 2352,
            'Disco É.sub': bytes(96),
        }
        self.criar(dados)
        antes = self.arq.read_bytes()
        estado, p = psx_ccd.preparar(self.raiz, self.arq, True)
        self.assertEqual(estado, 'preparado')
        for n, b in dados.items():
            self.assertEqual((p / n).read_bytes(), b)
        self.assertEqual(
            psx_ccd.preparar(self.raiz, self.arq, True),
            ('já conferido', p),
        )
        self.assertEqual(self.arq.read_bytes(), antes)

    def test_duplicata_ambigua(self):
        self.criar({'a.cp2': b'A', 'b.cp2': b'B'})
        with self.assertRaises(ValueError):
            recompor.duplicata(self.arq, {}, arcade.listar7)

# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso sob licença, sem garantia.
"""Integração com pwsh numa árvore descartável sob a própria raiz."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


class Scripts(unittest.TestCase):
    """Confere simulação, casos BR e limites de gravação."""

    def setUp(self):
        """Cria dois cartuchos iguais e uma dependência interna de Windows."""
        root = Path(__file__).resolve().parents[1]
        temp = root / '.retrodata-local'
        temp.mkdir(exist_ok=True)
        tmp = tempfile.TemporaryDirectory(dir=temp)
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name) / 'roms'
        for sistema in ('nes', 'windows', 'fbneo'):
            (self.d / sistema).mkdir(parents=True)
            (self.d / sistema / 'gamelist.xml').write_text('<gameList/>')
        for item in ['NormalizaNomesROMs.ps1','bindBRs.ps1']:
            shutil.copyfile(root / 'roms' / item, self.d / item)
        (self.d/'nes/A (BR).nes').write_bytes(b'exemplo')
        (self.d/'nes/B.nes').write_bytes(b'exemplo')
        (self.d/'nes/sumiu (BR).nes.sha256').write_text('x')
        (self.d/'nes/gamelist.xml').write_text(
            '<gameList><game><path>./A (BR).nes</path><name>A (BR)</name></game>'
            '<game><path>./B.nes</path><name>B</name></game></gameList>')
        (self.d/'windows/interno (BR).bin').write_bytes(b'exemplo')

    def rodar(self, nome, *args, falha=False):
        """Executa somente scripts copiados e impõe sucesso ou recusa esperada."""
        proc = subprocess.run(['pwsh','-NoProfile','-File',nome+'.ps1',*args],
                              cwd=self.d, capture_output=True, timeout=45)
        self.assertEqual(bool(proc.returncode), falha, proc.stdout[-700:]+proc.stderr[-700:])

    def snapshot(self):
        """Compara presença e bytes, incluindo arquivos auxiliares."""
        return {p: p.read_bytes() for p in self.d.rglob('*') if p.is_file()}

    def test_indice(self):
        """Conserva listas com um título e ignora controles órfãos."""
        self.rodar('bindBRs')
        self.assertEqual(json.loads((self.d/'brs.json').read_bytes()),
                         {'nes':{'arquivos':['A']}})
        antes = self.snapshot()
        self.rodar('bindBRs')
        self.assertEqual(antes, self.snapshot())

    def test_parcial(self):
        """Distingue homônimos, aceita escalar legado e protege subpasta ausente."""
        indice = self.d/'brs.json'
        indice.write_text('{"nes":{"arquivos":"A"}}')
        for nome in ('a', 'b'):
            pasta = self.d/'nes'/nome
            pasta.mkdir()
            (pasta/'Dr. Mário (BR).nes').touch()
        self.rodar('bindBRs')
        dados = json.loads(indice.read_bytes())['nes']
        for nome in ('a','b'):
            self.assertEqual(dados[nome]['arquivos'], ['Dr. Mário'])
        anterior = indice.read_bytes()
        (self.d/'nes/b/Dr. Mário (BR).nes').unlink()
        self.rodar('bindBRs', falha=True)
        self.assertEqual(anterior, indice.read_bytes())

    def test_simulacao(self):
        """Nenhum modo de análise altera bytes ou aceita alteração de arcade."""
        antes = self.snapshot()
        for args in [[],['-Fix','-VerifyOnly'],['-Fix','-WhatIf']]:
            self.rodar('NormalizaNomesROMs', *args)
        self.rodar('NormalizaNomesROMs','-Fix','-Sistemas','fbneo',falha=True)
        self.assertEqual(antes, self.snapshot())

    def test_renomeacao(self):
        """O controle lateral acompanha a ROM e o XML após a troca física."""
        import xml.etree.ElementTree as ET
        xml = self.d/'nes/gamelist.xml'
        xml.write_text(xml.read_text().replace('<name>B</name>', '<name>Beta</name>'))
        sha = self.d/'nes/B.nes.sha256'
        sha.write_text('0' * 64 + '  B.nes')
        self.rodar('NormalizaNomesROMs','-Fix','-Sistemas','nes')
        nome = ET.parse(xml).findall('game/path')[1].text
        self.assertIn('Beta', nome)
        self.assertEqual((self.d/'nes'/nome).read_bytes(), b'exemplo')
        self.assertFalse(sha.exists())
        self.assertTrue((self.d/'nes'/(nome + '.sha256')).is_file())

    def test_cartuchos(self):
        """Verifica deduplicação não destrutiva e repetição."""
        self.rodar('NormalizaNomesROMs','-Fix','-Sistemas','nes')
        self.assertEqual(len(list((self.d/'nes').glob('*.nes'))), 2)
        self.assertEqual(len(list((self.d/'nes').glob('*.nes.sha256'))), 3)
        self.assertTrue((self.d/'windows/interno (BR).bin').is_file())
        antes = self.snapshot()
        self.rodar('NormalizaNomesROMs','-Fix','-Sistemas','nes')
        self.assertEqual(antes, self.snapshot())


if __name__ == '__main__':
    unittest.main()

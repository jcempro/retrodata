# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso sob licença, sem garantia.
"""Ensaios da FT-002 com dados artificiais e lançador isolado."""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from acervo import transacao
from arcade import identificar, indexar
from controles import planejar
from fontes_abertas import filtrar
from restaurar import restaurar
from windows_pc import auditar


class Integracao(unittest.TestCase):
    """Usa raiz efêmera local, sem jogo real e sem rede."""

    def setUp(self):
        """Cria a árvore mínima de um jogo Windows."""
        base = ROOT/'.retrodata-local'
        base.mkdir(exist_ok=True)
        t = tempfile.TemporaryDirectory(dir=base)
        self.addCleanup(t.cleanup)
        self.raiz = Path(t.name)
        self.win = self.raiz/'roms/windows'
        self.pasta = self.win/'Nome (BR)'
        self.pasta.mkdir(parents=True)
        self.pc = self.pasta/'Jogo [1].pc'
        fonte = next((ROOT/'roms/windows').glob('Broforce*/*.pc'))
        self.pc.write_bytes(fonte.read_bytes().replace(b'Broforce.exe',b'bin/Nome teste.exe'))
        (self.pasta/'bin').mkdir()
        (self.pasta/'bin/Nome teste.exe').write_bytes(b'exemplo')
        self.mapa = self.pasta/'Nome (BR).sha256.json'
        self.mapa.write_bytes(b'{}')
        self.launcher = self.win/'windows.launcher.sh'
        self.launcher.write_bytes(b'#!/bin/bash\n')
        self.xml = self.win/'gamelist.xml'
        self.xml.write_bytes(b'<gameList><game id="1"><path>./Nome (BR)/Jogo [1].pc</path>'
                             b'<name>Jogo</name></game></gameList>')

    def test_windows(self):
        """Confere árvore aninhada, repetição e conflito entre dois mapas."""
        self.assertEqual(auditar(self.raiz)[0][2], 'vazio')
        auditar(self.raiz, True)
        self.assertEqual(auditar(self.raiz)[0][2], 'confere')
        antigo = self.mapa.read_bytes()
        auditar(self.raiz, True)
        self.assertEqual(antigo, self.mapa.read_bytes())
        (self.win/self.mapa.name).write_bytes(b'{}')
        with self.assertRaises(ValueError):
            auditar(self.raiz, True)

    def test_bash(self):
        """O encaminhador preserva o diretório e cada argumento literal, mesmo sem JSON."""
        bash = Path('C:/Program Files/Git/bin/bash.exe')
        if not bash.is_file():
            bash = shutil.which('bash')
        if not bash:
            self.skipTest('Bash ausente')
        self.mapa.unlink()
        self.launcher.write_bytes(b'#!/bin/bash\nprintf "%s\\n" "$@"\n')
        self.launcher.chmod(0o755)
        proc = subprocess.run([str(bash), '-c', 'exec bash "$1" "dois termos" "*" ""',
                               'teste', self.pc.as_posix()],
                              cwd=self.raiz,check=True,capture_output=True)
        linhas = proc.stdout.decode().splitlines()
        self.assertTrue(linhas[0].endswith('/Nome (BR)'))
        self.assertEqual(linhas[1:], ['bin/Nome teste.exe','dois termos','*',''])

    def test_launcher(self):
        """Simula Wine e prefixo numa cópia, com dependências externas desativadas."""
        bash = Path('C:/Program Files/Git/bin/bash.exe')
        if not bash.is_file():
            bash = shutil.which('bash')
        if not bash:
            self.skipTest('Bash ausente')
        bruto = (ROOT/'roms/windows/windows.launcher.sh').read_bytes()
        self.launcher.write_bytes(bruto.replace(b'/userdata/',b'$TEST_ROOT/userdata/'))
        self.launcher.chmod(0o755)
        runner = self.raiz/'teste-wine'
        runner.write_bytes(b'#!/bin/bash\nif [ "$1" = wineboot ]; then touch "$WINEPREFIX/system.reg"; '
                           b'else printf "%s\\n" "$PWD" "$@" > "$TEST_ROOT/recebido"; fi\n')
        runner.chmod(0o755)
        (self.pasta/'config.sh').write_bytes(b'exit 81\n')
        comando = ('export TEST_ROOT="$PWD" RUNNER="$PWD/teste-wine" '
                   'RETRODATA_ALLOW_CONFIG=0 RETRODATA_ALLOW_DEPS=0 RETRODATA_ALLOW_REG=0; '
                   'exec bash "$1" "dois termos" "*" ""')
        proc = subprocess.run([str(bash),'-c',comando,'teste',self.pc.as_posix()],
                              cwd=self.raiz,capture_output=True,timeout=40)
        self.assertEqual(proc.returncode,0,proc.stderr)
        linhas = (self.raiz/'recebido').read_text().splitlines()
        self.assertTrue(linhas[0].endswith('/Nome (BR)/bin'))
        self.assertEqual(linhas[1:],['Nome teste.exe','dois termos','*',''])
        estado = self.raiz/'userdata/saves/windows/Nome (BR)/.state'
        self.assertEqual(estado.read_text().strip(),'status=ok')

    def test_restaurar(self):
        """Confere reserva, dependências, texto e recusa de edição mais recente."""
        alvo = self.pasta/'a.png'
        copia = self.pasta/'b.png'
        for p in [alvo,copia]:
            p.write_bytes(b'abc')
        h = hashlib.sha256(b'abc').hexdigest()
        lote = transacao(self.raiz, [(self.mapa,b'{}',b'{"novo":1}')], [],
                         [(copia,alvo,h)], [])
        self.assertEqual(restaurar(self.raiz,lote.name), 2)
        self.mapa.write_bytes(b'outro')
        with self.assertRaises(ValueError):
            restaurar(self.raiz,lote.name,True)
        self.assertFalse(copia.exists())
        self.mapa.write_bytes(b'{"novo":1}')
        restaurar(self.raiz,lote.name,True)
        self.assertEqual(copia.read_bytes(), b'abc')
        self.assertEqual(self.mapa.read_bytes(), b'{}')

    def test_controle(self):
        """O hash efetivo impede reservar por simples igualdade de controles."""
        jogo = self.win/'Jogo.bin'
        jogo.write_bytes(b'conteudo')
        self.xml.write_bytes(self.xml.read_bytes().replace(b'Nome (BR)/Jogo [1].pc',b'Jogo.bin'))
        h = hashlib.sha256(b'conteudo').hexdigest()
        for nome in ['Antigo.bin','Jogo.bin']:
            (self.win/(nome+'.sha256')).write_text(h+'  '+nome)
        _, textos, pares, mover = planejar(self.raiz,set())
        self.assertEqual(len(mover),1)
        jogo.write_bytes(b'outro')
        self.assertFalse(planejar(self.raiz,set())[3])
        jogo.write_bytes(b'conteudo')
        lote = transacao(self.raiz,textos,[],[],pares,mover)
        self.assertFalse(planejar(self.raiz,set())[3])
        restaurar(self.raiz,lote.name,True)
        self.assertTrue((self.win/'Antigo.bin.sha256').exists())

    def test_dat(self):
        """Preserva dependência de clone e recusa conjunto parcial."""
        dat = ET.fromstring('<datafile><game name="filho" cloneof="pai" romof="pai">'
                            '<rom name="x" size="1" crc="aaaa0000"/>'
                            '<rom name="y" size="2" crc="bbbb0000" merge="y"/>'
                            '</game></datafile>')
        indices = indexar(dat)
        info = identificar([('x',1,'aaaa0000')],*indices)
        self.assertEqual((info['modo'],info['pai']),('split','pai'))
        self.assertEqual(identificar([('x',2,'aaaa0000')],*indices)['estado'],'sem-correspondencia')

    def test_importacao(self):
        """Vários papéis da mesma entrada geram uma cópia e um segundo lote vazio."""
        from entrada import comparar, importar
        base = self.raiz/'.retrodata-local/entrada/windows'
        (base/'media/image').mkdir(parents=True)
        (self.win/'media/image').mkdir(parents=True)
        (base/'media/image/foto.png').write_bytes(b'\x89PNG\r\n\x1a\nabc')
        m = dict(versao=1,sistema='windows',itens=[
            dict(jogo='./Nome (BR)/Jogo [1].pc',campo=c,entrada='./media/image/foto.png')
            for c in ['image','mix']])
        (base/'manifesto.json').write_text(json.dumps(m))
        def lote():
            """Recalcula o plano entre execuções."""
            return importar(self.raiz,'windows',list(comparar(self.raiz,'windows')),True)
        saida,total = lote()
        self.assertEqual(total,2)
        self.assertEqual(saida[0]['caminho'],saida[1]['caminho'])
        self.assertEqual(lote()[1],0)
        self.assertEqual(len(list((self.win/'media/image').glob('*'))),1)

    def test_ccd(self):
        """O descritor e as duas trilhas precisam compartilhar base e setores."""
        from psx_ccd import validar
        itens = [('Jogo.ccd',728,''),('Jogo.img',2352,''),('Jogo.sub',96,'')]
        self.assertEqual(validar(itens),1)
        itens[-1] = ('Jogo.sub',95,'')
        with self.assertRaises(ValueError):
            validar(itens)

    def test_regiao(self):
        """Datas parciais ou pertencentes a outro país não viram dia exato."""
        evento = dict(data='1993-03-26',precisao=11,calendario='Q1985727',
                      plataformas=['Q183259'],regioes=['Q17'])
        ficha = dict(qid='Q1',plataformas=['Q183259'],datas=[evento])
        self.assertEqual(filtrar(ficha,'Q183259','Q17'),'1993-03-26')
        with self.assertRaises(ValueError):
            filtrar(ficha,'Q183259','Q30')
        evento['precisao'] = 9
        with self.assertRaises(ValueError):
            filtrar(ficha,'Q183259','Q17')

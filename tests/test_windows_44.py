# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso sob licença, sem garantia.
"""Provas locais do caminho EmulationStation → sh → .pc → Wine simulado."""
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
ES = ROOT/'system/configs/emulationstation'
sys.path.insert(0, str(ES))
import retrodata_windows as ponte


class Windows44(unittest.TestCase):
    """Isola caminhos e processos, sem ler ou criar executáveis de jogos reais."""

    def setUp(self):
        """Cria um título artificial com espaços, colchetes e subpasta."""
        base = ROOT/'.retrodata-local'
        base.mkdir(exist_ok=True)
        tmp = tempfile.TemporaryDirectory(dir=base)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.pasta = self.root/'roms/windows'
        self.pc = self.pasta/'Shank 2 (USA)'/'Shank 2 [337076].pc'
        self.exe = self.pc.parent/'bin/Shank2.exe'
        self.exe.parent.mkdir(parents=True)
        self.exe.touch()
        self.pc.write_bytes((ROOT/'roms/windows'/self.pc.relative_to(self.pasta)).read_bytes())
        self.launcher = self.pasta/'windows.launcher.sh'
        self.launcher.write_bytes((ROOT/'roms/windows/windows.launcher.sh').read_bytes())
        self.launcher.chmod(0o755)
        self.xml = self.pasta/'gamelist.xml'
        self.xml.write_text('<gameList><game id="337076"><path>./Shank 2 (USA)/Shank 2 [337076].pc'
                            '</path><name>Shank 2</name></game></gameList>')
        self.argv = ['-system','windows','-gameinfoxml','/tmp/game.xml','-systemname','Windows']

    def test_overlay(self):
        """Simula substituições do frontend e intercepta o execvp final."""
        cfg = ET.parse(ES/'es_systems_retrodata.cfg')
        sistema = cfg.find('system')
        self.assertEqual([n.tag for n in sistema],['name','command'])
        self.assertEqual(sistema.findtext('name'),'windows')
        cmd = sistema.findtext('command')
        variaveis = {'ROM':shlex.quote(str(self.pc)), 'SYSTEM':'windows',
                     'GAMEINFOXML':'/tmp/game.xml','SYSTEMNAME':'Windows',
                     'CONTROLLERSCONFIG':'-p1index 0 -p1name "Meu controle"'}
        for token, valor in variaveis.items():
            cmd = cmd.replace('%'+token+'%',valor)
        args = shlex.split(cmd)
        self.assertEqual(args[:4],['/usr/bin/python3','-I','-B',
                         '/userdata/system/configs/emulationstation/retrodata_windows.py'])
        with patch.dict(os.environ), patch.object(ponte,'PASTA',self.pasta), patch.object(sys,'argv',args[3:]), \
                patch.object(os,'execvp') as chamada:
            ponte.main()
        chamada.assert_called_once_with('batocera-launch',
            ['batocera-launch','-rom',str(self.pc),'-p1index','0','-p1name','Meu controle',
             *self.argv,'-emulator','sh','-core','sh'])

    def test_formato_nativo(self):
        """Diretório .pc e formatos nativos mantêm as opções do Batocera."""
        for sufixo in ['.pc','.wine','.exe','.wsquashfs','.wtgz']:
            nativo = self.pasta/('Outro'+sufixo)
            if sufixo in ('.pc','.wine'):
                nativo.mkdir()
            else:
                nativo.touch()
            self.assertEqual(ponte.comando(self.pasta,nativo,self.argv),
                             ['batocera-launch','-rom',str(nativo),*self.argv])
        with self.assertRaises(ValueError):
            ponte.comando(self.pasta,self.exe,self.argv)

    def test_diagnostico(self):
        """Simula a imagem instalada e confere conflitos sem abrir nenhum EXE."""
        from types import SimpleNamespace
        base = self.root/'userdata/system/configs/emulationstation'
        base.mkdir(parents=True)
        cfg = self.root/'usr/share/emulationstation/es_systems.cfg'
        cfg.parent.mkdir(parents=True)
        cfg.write_text('<systemList><system><name>windows</name><extension>.pc .exe</extension>'
                       '</system></systemList>')
        versao = self.root/'usr/share/batocera/batocera.version'
        versao.parent.mkdir(parents=True)
        versao.write_text('44 2026/09/04')
        bash = self.root/'bin/bash'
        bash.parent.mkdir()
        bash.touch()
        shutil.copyfile(ES/'es_systems_retrodata.cfg',base/'es_systems_retrodata.cfg')
        shutil.copyfile(ES/'retrodata_windows.py',base/'retrodata_windows.py')
        with patch.object(ponte,'PASTA',self.pasta), patch.object(shutil,'which',return_value='batocera-launch'), \
                patch('importlib.metadata.entry_points',return_value=[SimpleNamespace(name='sh')]), \
                patch.object(subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout='wine')) as verificar:
            self.assertEqual(ponte.verificar(self.root),0)
            self.assertIn('--verificar', verificar.call_args.args[0])
            (base/'es_systems_extra.cfg').write_text(
                '<systemList><system><name>windows</name><extension>.exe</extension></system></systemList>')
            with self.assertRaisesRegex(ValueError,'extensão'):
                ponte.verificar(self.root)
            (base/'es_systems_extra.cfg').write_text(
                '<systemList><system><name>windows</name><command>outro</command></system></systemList>')
            with self.assertRaisesRegex(ValueError,'conflito'):
                ponte.verificar(self.root)
            versao.write_text('43')
            with self.assertRaisesRegex(ValueError,'44'):
                ponte.verificar(self.root)

    def test_forcado(self):
        """Evita pares concorrentes ao receber opções extras do frontend."""
        args = self.argv+['-emulator','wine','-core','wine-tkg']
        cmd = ponte.comando(self.pasta,self.pc,args)
        self.assertEqual(cmd[-4:],['-emulator','sh','-core','sh'])
        self.assertEqual(cmd.count('-emulator'),1)
        self.assertNotIn('wine',cmd)

    def test_recusas(self):
        """Recusa vínculos ambíguos, destinos externos e comandos adicionais."""
        original = self.pc.read_bytes()
        for alterado in (original+b'echo extra\n', original.replace(b'\n',b'\r\n'),
                         original.replace(b'bin/Shank2.exe',b'../outro.exe'),
                         original.replace(b'bin/Shank2.exe',b'$(echo oi).exe')):
            self.pc.write_bytes(alterado)
            with self.assertRaises(ValueError):
                ponte.comando(self.pasta,self.pc,self.argv)
        self.pc.write_bytes(original)
        self.xml.write_bytes(self.xml.read_bytes().replace(b'337076"',b'81459"'))
        with self.assertRaisesRegex(ValueError,'segurança'):
            ponte.comando(self.pasta,self.pc,self.argv)
        self.xml.write_text('<gameList/>')
        with self.assertRaises(ValueError):
            ponte.comando(self.pasta,self.pc,self.argv)
        with self.assertRaisesRegex(ValueError,'segurança'):
            ponte.comando(self.pasta,self.pasta/ponte.BLOQUEADO/'qualquer.exe',self.argv)

    def test_wine_batocera(self):
        """Exercita a resolução e a execução com diretórios do alvo simulados."""
        bash = Path('C:/Program Files/Git/bin/bash.exe')
        if not bash.is_file():
            bash = shutil.which('bash')
        if not bash:
            self.skipTest('Bash indisponível')
        # Reproduz apenas os caminhos do SO. A lógica é a do launcher versionado.
        data = self.launcher.read_bytes()
        for caminho in (b'/usr/wine', b'/usr/bin/batocera-settings-get', b'/userdata'):
            data = data.replace(caminho,b'$TEST_ROOT'+caminho)
        self.launcher.write_bytes(data)
        runner = self.root/'usr/wine/wine-tkg/bin/wine'
        runner.parent.mkdir(parents=True)
        runner.write_bytes(b'#!/bin/bash\nif [ "$1" = wineboot ]; then touch "$WINEPREFIX/system.reg"; '
                           b'else printf "%s\\n" "$PWD" "$1" > "$TEST_ROOT/recebido"; fi\n')
        runner.chmod(0o755)
        def executar(script):
            """Usa o mesmo ambiente de teste para diagnóstico e lançamento."""
            return subprocess.run([str(bash),'-c','export TEST_ROOT="$PWD"; unset RUNNER; '
                                   'export RETRODATA_ALLOW_CONFIG=0 RETRODATA_ALLOW_REG=0 '
                                   'RETRODATA_ALLOW_DEPS=0; '+script,'teste',
                                   self.pc.as_posix(),self.launcher.as_posix()],
                                  cwd=self.root,capture_output=True,timeout=30)
        teste = executar('bash "$2" --verificar "$(dirname "$1")"')
        self.assertEqual(teste.returncode,0,teste.stderr)
        self.assertIn(b'/usr/wine/wine-tkg/bin/wine',teste.stdout)
        self.assertFalse((self.root/'userdata').exists())
        self.assertFalse((self.pc.parent/'launch.log').exists())
        cmd = ponte.comando(self.pasta,self.pc,self.argv)
        self.assertEqual(cmd[-4:],['-emulator','sh','-core','sh'])
        # O emulador sh da v44 entrega o arquivo ao Bash sem argumentos extras.
        proc = executar('exec bash "$1"')
        self.assertEqual(proc.returncode,0,proc.stderr)
        pasta,nome = (self.root/'recebido').read_text().splitlines()
        self.assertTrue(pasta.endswith('/Shank 2 (USA)/bin'))
        self.assertEqual(nome,'Shank2.exe')
        runner.unlink()
        self.assertNotEqual(executar('bash "$2" --verificar "$(dirname "$1")"').returncode,0)

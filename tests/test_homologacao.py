# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso sob licença, sem
# garantia.
"""Homologação em uma instalação artificial, sem iniciar Wine ou
jogos.
"""

import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
ES = ROOT / 'system/configs/emulationstation'
sys.path.insert(0, str(ES))
import homologar_windows as h  # noqa: E402


class Homologacao(unittest.TestCase):
    """Isola o sistema, scripts, catálogo, registro e histórico
    sob uma raiz efêmera.
    """

    def setUp(self):
        """Monta a imagem 44 e um título artificial com os
        encaminhadores reais.
        """
        base = ROOT / '.retrodata-local'
        base.mkdir(exist_ok=True)
        tmp = tempfile.TemporaryDirectory(dir=base)
        self.addCleanup(tmp.cleanup)
        self.raiz = Path(tmp.name)
        for nome in ('bin/bash', 'usr/bin/python3'):
            arq = self.gravar(nome, 'simulado')
            arq.chmod(0o755)
        self.versao = self.gravar(
            'usr/share/batocera/batocera.version', '44 2026'
        )
        self.gravar(
            'usr/share/emulationstation/es_systems.cfg',
            '<systemList><system><name>windows</name>'
            '<path>/userdata/roms/windows</path>'
            '<extension>.pc .exe</extension></system></systemList>',
        )
        self.es = (
            self.raiz / 'userdata/system/configs/emulationstation'
        )
        self.es.mkdir(parents=True)
        for nome in (
            'es_systems_retrodata.cfg',
            'retrodata_windows.py',
        ):
            shutil.copyfile(ES / nome, self.es / nome)
        self.pasta = self.raiz / 'userdata/roms/windows'
        self.pc = self.pasta / 'Shank 2 (USA)' / 'Shank 2 [337076].pc'
        self.exe = self.gravar(
            self.pc.parent / 'bin/Shank2.exe', 'conteúdo artificial'
        )
        shutil.copyfile(
            ROOT / 'roms/windows' / self.pc.relative_to(self.pasta),
            self.pc,
        )
        self.launcher = self.pasta / 'windows.launcher.sh'
        shutil.copyfile(
            ROOT / 'roms/windows/windows.launcher.sh', self.launcher
        )
        self.launcher.chmod(0o755)
        mapa = {
            self.pc.name: hashlib.sha256(
                self.pc.read_bytes()
            ).hexdigest(),
            'bin': {
                self.exe.name: hashlib.sha256(
                    self.exe.read_bytes()
                ).hexdigest()
            },
        }
        self.mapa = self.gravar(
            self.pc.parent / 'Shank 2 (USA).sha256.json',
            json.dumps(mapa),
        )
        self.xml = self.gravar(
            self.pasta / 'gamelist.xml',
            '<gameList><game id="337076">'
            '<path>./Shank 2 (USA)/Shank 2 [337076].pc'
            '</path></game></gameList>',
        )
        self.prefixo = (
            self.raiz / 'userdata/saves/windows' / self.pc.parent.name
        )
        self.gravar(self.prefixo / 'system.reg', 'REG')
        self.log = self.pc.parent / 'launch.log'
        self.sessao = (
            '[2026-11-25 10:00:00] ==== START Shank 2 (USA) ====\n'
            '[2026-11-25 10:00:01] [ROTA] '
            'EmulationStation -> batocera-launch -> sh -> .pc\n'
            '[2026-11-25 10:00:02] [WINE] wine\n'
            '[2026-11-25 10:00:03] [RUN] tentativa 1\n'
        )
        self.gravar(self.log, self.sessao + 'texto confidencial\n')
        self.estado = self.gravar(
            self.prefixo / '.state', 'status=ok\n'
        )
        for alvo, retorno in [
            ('platform.machine', 'x86_64'),
            (
                'importlib.metadata.entry_points',
                [SimpleNamespace(name='sh')],
            ),
            ('shutil.which', '/usr/bin/simulado'),
            (
                'subprocess.run',
                SimpleNamespace(returncode=0, stdout=b'wine\n'),
            ),
        ]:
            contexto = patch(alvo, return_value=retorno)
            self.addCleanup(contexto.stop)
            self.bash = contexto.start()

    def gravar(self, relativo, texto):
        """Grava exclusivamente na raiz da prova."""
        alvo = self.raiz / relativo
        alvo.relative_to(self.raiz)
        alvo.parent.mkdir(parents=True, exist_ok=True)
        alvo.write_text(texto, encoding='utf8')
        return alvo

    def snapshot(self):
        """Compara conteúdo e data inclusive nos prefixos, sem
        incluir os relatórios.
        """
        return {
            p: (p.stat().st_mtime_ns, p.read_bytes())
            for p in self.raiz.rglob('*')
            if p.is_file() and 'retrodata-windows' not in p.parts
        }

    def test_publicacao_exclusiva(self):
        """Gera dois pares sem alterar entradas ou revelar o texto
        do log.
        """
        self.gravar(self.pc.parent / 'config.sh', 'exit 1')
        self.gravar(self.pc.parent / 'install.reg', 'privado')
        antes = self.snapshot()
        with redirect_stdout(io.StringIO()):
            for _ in range(2):
                self.assertEqual(h.main([], self.raiz), 0)
        self.assertEqual(antes, self.snapshot())
        pares = list(
            (
                self.raiz / 'userdata/system/logs/retrodata-windows'
            ).iterdir()
        )
        self.assertEqual(len(pares), 2)
        for pasta in pares:
            doc = json.loads(
                (pasta / 'diagnostico.json').read_bytes()
            )
            self.assertEqual(doc['resumo'], {'OK': 1})
            self.assertNotIn('confidencial', str(doc))
            txt = (pasta / 'diagnostico.txt').read_text('utf8')
            self.assertIn('config.sh presente', txt)
            self.assertNotIn('privado', txt)
        self.assertEqual(self.bash.call_count, 4)
        chamada = self.bash.call_args
        self.assertEqual(
            chamada.args[0][-4:],
            ['-s', '--', '--verificar', str(self.pc.parent)],
        )
        self.assertEqual(
            chamada.kwargs['input'], self.launcher.read_bytes()
        )
        self.assertNotIn('BASH_ENV', chamada.kwargs['env'])

    def test_sem_historico(self):
        """O primeiro uso não cria prefixos, logs ou relatórios em
        --stdout.
        """
        self.estado.unlink()
        (self.prefixo / 'system.reg').unlink()
        self.prefixo.rmdir()
        self.log.unlink()
        antes = self.snapshot()
        with redirect_stdout(io.StringIO()) as saida:
            self.assertEqual(h.main(['--stdout'], self.raiz), 3)
        self.assertEqual(
            json.loads(saida.getvalue())['resumo'], {'PENDENTE': 1}
        )
        self.assertFalse(self.prefixo.exists())
        self.assertFalse(
            (self.raiz / 'userdata/system/logs').exists()
        )
        self.assertEqual(antes, self.snapshot())

    def test_ultimo_evento(self):
        """Um sucesso anterior não valida uma falha, interrupção
        ou execução fora do menu.
        """
        for trecho, esperado in [
            (
                self.sessao + '[2026-11-25 10:00:04] [ERRO] falha',
                'FALHA',
            ),
            (self.sessao.replace('[ROTA]', ''), 'PENDENTE'),
            (
                self.sessao
                + '[2026-11-25 10:00:05] [FAIL] tentativa 1',
                'PENDENTE',
            ),
            (
                self.sessao
                + '[2026-11-25 10:00:05] [DEPS] não aplicado',
                'PENDENTE',
            ),
        ]:
            self.gravar(self.log, self.sessao + trecho)
            self.gravar(self.estado, 'status=ok')
            self.assertEqual(
                h.historico(self.raiz, self.pc.parent)[0], esperado
            )
        self.gravar(
            self.log,
            self.sessao
            + '[2026-11-25 10:00:05] [RUN] fallback DXVK OFF\n',
        )
        self.gravar(self.estado, 'status=ok')
        self.assertIn(
            'fallback DXVK OFF',
            h.historico(self.raiz, self.pc.parent)[1],
        )
        os.utime(self.estado, (1600000000, 1600000000))
        self.assertEqual(
            h.historico(self.raiz, self.pc.parent)[0], 'PENDENTE'
        )

    def test_falhas_simultaneas(self):
        """Aponta conflito do frontend, alteração do binário,
        prefixo e runner indisponível.
        """
        self.gravar(
            self.es / 'es_systems_outro.cfg',
            '<systemList><system><name>windows</name>'
            '<command>outro</command></system></systemList>',
        )
        self.gravar(self.exe, 'alterado')
        self.gravar(self.prefixo / 'system.reg', '')
        self.bash.side_effect = [
            SimpleNamespace(returncode=0),
            subprocess.TimeoutExpired('bash', 10),
        ]
        rel = h.homologar(self.raiz)
        erros = [
            t
            for t in rel['sistema'] + rel['jogos'][0]['testes']
            if t['estado'] == 'FALHA'
        ]
        self.assertEqual(
            {t['codigo'] for t in erros},
            {'frontend', 'integridade', 'prefixo', 'wine'},
        )
        self.assertTrue(all(t['acao'] for t in erros))
        self.assertEqual(rel['saida'], 1)

    def test_suspenso(self):
        """Nem consulta o caminho suspenso. Continua conferindo o
        outro título.
        """
        self.gravar(
            self.xml,
            self.xml.read_text().replace(
                '</gameList>',
                '<game id="81459">'
                '<path>./suspenso/entrada.pc</path></game></gameList>',
            ),
        )
        with patch.object(h, 'seguro', wraps=h.seguro) as acesso:
            rel = h.homologar(self.raiz)
            self.assertFalse(
                any(
                    'suspenso' in str(c.args[1])
                    for c in acesso.call_args_list
                )
            )
        self.assertEqual(rel['resumo'], {'OK': 1, 'BLOQUEADO': 1})
        self.assertEqual(rel['saida'], 3)
        self.assertEqual(self.bash.call_count, 2)

    def test_instalacao_divergente(self):
        """Nenhuma sonda Bash com versão, launcher ou ponte de
        outra revisão.
        """
        for arquivo in (
            self.versao,
            self.launcher,
            self.es / 'retrodata_windows.py',
        ):
            original = arquivo.read_bytes()
            self.gravar(arquivo, 'raise AssertionError()')
            self.assertEqual(h.homologar(self.raiz)['saida'], 1)
            self.bash.assert_not_called()
            arquivo.write_bytes(original)

    def test_ambiguidades(self):
        """Recusa mapas duplicados, chaves repetidas e catálogo
        com DTD.
        """
        outra = self.gravar(self.pasta / self.mapa.name, '{}')
        with self.assertRaisesRegex(ValueError, 'dois mapas'):
            h.integridade(self.pc, self.exe)
        outra.unlink()
        self.gravar(self.mapa, '{"bin":1,"BIN":2}')
        with self.assertRaisesRegex(ValueError, 'conflito'):
            h.integridade(self.pc, self.exe)
        self.gravar(self.xml, '<!DOCTYPE gameList><gameList/>')
        self.assertEqual(h.homologar(self.raiz)['saida'], 1)

    def test_publicacao_bloqueada(self):
        """Repete um bloqueio breve e preserva um destino ocupado."""
        origem = self.raiz / 'parcial'
        destino = self.raiz / 'relatorio'
        origem.mkdir()
        erro = PermissionError()
        erro.winerror = 5
        with (
            patch.object(
                Path, 'rename', side_effect=[erro, destino]
            ) as mover,
            patch('time.sleep') as esperar,
        ):
            h.publicar(origem, destino)
            self.assertEqual(mover.call_count, 2)
            esperar.assert_called_once()
        destino.mkdir()
        anterior = self.gravar(destino / 'prova', 'original')
        with self.assertRaisesRegex(ValueError, 'já existente'):
            h.publicar(origem, destino)
        self.assertEqual(anterior.read_text(), 'original')
        self.assertTrue(origem.exists())

    def test_erro_gravacao(self):
        """Recupera o diagnóstico no terminal mesmo sem espaço no
        volume.
        """
        with (
            patch.object(
                h, 'salvar', side_effect=OSError('sem espaço')
            ),
            redirect_stderr(io.StringIO()),
            redirect_stdout(io.StringIO()) as saida,
        ):
            self.assertEqual(h.main([], self.raiz), 1)
        doc = json.loads(saida.getvalue())
        self.assertEqual(doc['erro_de_gravacao'], 'sem espaço')
        self.assertEqual(doc['resumo'], {'OK': 1})

    def test_inventario(self):
        """Avisa sobre um órfão e mantém separada a rota nativa
        por diretório.
        """
        (self.pasta / 'nativo.pc').mkdir()
        self.gravar(self.pasta / 'avulso' / 'orfao.pc', 'sem vínculo')
        self.gravar(
            self.xml,
            self.xml.read_text().replace(
                '</gameList>',
                '<game><path>./nativo.pc</path></game></gameList>',
            ),
        )
        rel = h.homologar(self.raiz)
        self.assertEqual(rel['resumo'], {'OK': 1, 'NATIVO': 1})
        self.assertEqual(rel['saida'], 3)
        self.assertIn('orfao.pc', h.texto(rel))

    def test_ausencia_plugin(self):
        """A falta do sh impede a aprovação mesmo com histórico
        positivo.
        """
        with patch(
            'importlib.metadata.entry_points', return_value=[]
        ):
            rel = h.homologar(self.raiz)
        self.assertEqual(rel['saida'], 1)
        self.assertIn('FALHA | emulador', h.texto(rel))


class BashReal(unittest.TestCase):
    """Confere a leitura por stdin no Bash real e interrompe antes
    da execução.
    """

    def test_sondagem(self):
        """Usa somente o launcher auditado com um runner de teste
        que jamais deve rodar.
        """
        bash = Path('C:/Program Files/Git/bin/bash.exe')
        if not bash.is_file():
            bash = shutil.which('bash')
        if not bash:
            self.skipTest('Bash indisponível')
        base = ROOT / '.retrodata-local'
        base.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=base) as tmp:
            pasta = Path(tmp) / 'Jogo (teste)'
            pasta.mkdir()
            dados = (
                ROOT / 'roms/windows/windows.launcher.sh'
            ).read_bytes()
            self.assertEqual(
                hashlib.sha256(dados).hexdigest(), h.LAUNCHER
            )
            # Mapeia as raízes para o ambiente temporário, inclusive
            # em caso de regressão.
            dados = dados.replace(
                b'/usr/wine', b'./usr/wine'
            ).replace(b'/userdata', b'./userdata')
            dados = dados.replace(
                b'/usr/bin/batocera-settings-get', b'./sem-settings'
            )
            falso = Path(tmp) / 'usr/wine/wine-tkg/bin/wine'
            falso.parent.mkdir(parents=True)
            falso.write_bytes(
                b'#!/bin/bash\ntouch proibido\nexit 1\n'
            )
            falso.chmod(0o755)
            executar = subprocess.run

            def ambiente(args, **opcoes):
                """Adapta o caminho do Bash ao host e mantém os
                parâmetros da sonda.
                """
                args[0] = str(bash)
                args[-1] = pasta.name
                if os.name == 'nt':
                    opcoes['env']['SystemRoot'] = os.environ[
                        'SystemRoot'
                    ]
                return executar(args, cwd=tmp, **opcoes)

            with (
                patch('subprocess.run', side_effect=ambiente),
                patch('shutil.which', side_effect=lambda n, path: n),
            ):
                self.assertEqual(
                    h.shell(Path(tmp), dados, pasta),
                    './usr/wine/wine-tkg/bin/wine',
                )
            self.assertEqual(
                set(Path(tmp).iterdir()), {pasta, Path(tmp) / 'usr'}
            )
            self.assertFalse(list(pasta.iterdir()))

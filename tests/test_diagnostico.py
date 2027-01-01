# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia.
"""Simula o alvo em diretórios isolados, sem hardware e sem rede."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [
    str(ROOT / 'scripts'),
    str(ROOT / 'system/configs/emulationstation'),
]
import arcade  # noqa: E402
import diagnostico as pc  # noqa: E402
import homologar_44 as h  # noqa: E402
import perfil_tv as tv  # noqa: E402


class Homologacao(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bruto = arcade.pacote(ROOT)

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.r = Path(t.name).resolve()
        self.d = self.r / 'userdata'
        self.p = self.arq('userdata/' + h.PACOTE, self.bruto)
        self.arq('usr/share/batocera/batocera.version', b'44 2026')
        self.arq(
            'userdata/system/batocera.conf',
            b'# local\nwifi.key=segredo\n',
        )
        self.mount = self.arq(
            'proc/self/mountinfo',
            b'1 2 0:1 / /userdata rw - ext4 /dev/fake rw',
        )
        self.a = h.Auditoria(tv, self.p, self.r, sonda=lambda *x: '')
        self.args = SimpleNamespace(
            corrigir=False,
            rapido=False,
            instalar_servico=False,
            leve=True,
        )

    def arq(self, nome, b=b''):
        p = self.r / nome
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b)
        return p

    def test_pacote_real(self):
        self.a.integridade()
        self.assertTrue(self.a.versoes)
        self.assertTrue(
            set(tv.WINDOWS + tv.ARCADE) <= self.a.distribuidos.keys()
        )
        r = subprocess.run(
            [
                sys.executable,
                '-I',
                '-B',
                str(self.p),
                '--homologar',
                '--rapido',
                '--corrigir',
            ],
            capture_output=True,
        )
        self.assertEqual(r.returncode, 2)
        self.assertIn(b'modo r', r.stderr)

    def test_alvo_recusado(self):
        self.arq('usr/share/batocera/batocera.version', b'440')
        self.args.corrigir = True
        self.assertEqual(h.executar(tv, self.p, self.args, self.r), 2)
        self.assertFalse((self.d / h.LOG).exists())

    def test_noexec_e_findmnt(self):
        self.mount.write_bytes(
            self.mount.read_bytes().replace(b'rw -', b'rw,noexec -')
        )
        self.a.disco()
        self.assertFalse(self.a.gravavel)
        self.mount.unlink()
        self.a.sonda = lambda *args: (
            'rw' if 'OPTIONS' in args else 'ext4'
        )
        self.a.disco()
        self.assertTrue(self.a.gravavel)

    def test_hdmi_gpu(self):
        for n, b in [
            ('enabled', b'enabled'),
            ('status', b'connected'),
            ('modes', b'1920x1080\n3840x2160'),
        ]:
            self.arq('sys/class/drm/card0-HDMI-A-1/' + n, b)
        self.a.sonda = lambda *x: {
            'xrandr': '  1920x1080  60.00*+',
            'glxinfo': 'OpenGL renderer string: llvmpipe',
        }.get(x[0], '')
        self.a.hdmi()
        self.a.gpu()
        self.assertEqual(
            [i['estado'] for i in self.a.itens], [h.OK, h.FALHA]
        )

    def test_som_controles(self):
        self.arq('dev/input/event2')
        self.a.sonda = lambda *x: {
            'list': 'sink',
            'get-default-sink': 'hdmi',
            'get-sink-mute': 'Mute: no',
            'info': 'ID_INPUT_JOYSTICK=1',
            '--list': 'Found 2 joysticks',
        }.get(x[1], '')
        self.a.audio()
        self.a.controles()
        self.assertEqual(
            [i['estado'] for i in self.a.itens], [h.PEND, h.OK]
        )
        self.assertIs(
            self.a.itens[0]['dados']['fluxo_silencioso'], False
        )

    def test_original_preservado(self):
        self.a.integridade()
        self.arq('userdata/' + tv.ARCADE[0], b'custom')
        self.a.instalacao('fbneo', tv.ARCADE)
        self.assertFalse(self.a.mudancas)
        self.assertEqual(self.a.itens[-1]['estado'], h.FALHA)

    def test_reparo_reversivel(self):
        self.arq('userdata/roms/fbneo/gamelist.xml', b'<gameList/>')
        self.args.corrigir = self.args.instalar_servico = True
        self.a.verificado = True
        antes = (self.d / tv.CONF).read_bytes()
        rel = self.a.rodar(self.args)
        self.assertTrue(rel['reserva'])
        self.assertNotIn(b'segredo', h.serializar(rel))
        self.assertEqual(
            (self.d / tv.SERVICO).read_bytes(), h.servico(self.a.hash)
        )
        self.assertTrue((self.d / tv.ARCADE[0]).exists())
        self.assertIn(
            b'wifi.key=segredo', (self.d / tv.CONF).read_bytes()
        )
        tv.restaurar(self.d, self.r / 'boot', rel['reserva'])
        self.assertEqual((self.d / tv.CONF).read_bytes(), antes)
        for n in [*tv.ARCADE, tv.SERVICO]:
            self.assertFalse((self.d / n).exists())

    def test_servico_personalizado(self):
        self.arq('userdata/' + tv.SERVICO, b'# interno')
        with self.assertRaises(ValueError):
            self.a.servico(True)
        self.assertFalse(self.a.mudancas)

    def test_processo_em_uso(self):
        self.arq('proc/101/comm', b'pcsx2-qt\n')
        self.a.verificado = self.a.gravavel = self.a.integro = True
        with self.assertRaises(RuntimeError):
            self.a.corrigir(self.args)

    def test_privacidade(self):
        self.arq(
            'userdata/system/logs/es_launch_stderr.log',
            b'password segredo VK_ERROR',
        )
        self.arq(
            'userdata/system/.retrodata-arcade.json',
            (
                b'{"eventos":[{"arquivo":"segredo [42].z'
                b'ip","retorno":1,"avisos":["segredo"]}]}'
            ),
        )
        self.a.incidentes()
        self.a.registros()
        b = h.serializar(self.a.itens)
        self.assertNotIn(b'segredo', b)
        self.assertIn(b'vulkan', b)
        self.assertIn(b'42', b)

    def test_catalogo_inseguro(self):
        with self.assertRaises(ValueError):
            h.xml(b'<!DOCTYPE x><x/>')
        self.arq(
            'userdata/roms/windows/gamelist.xml',
            (
                b'<gameList><game id="81459"><path>./ignorar</path><'
                b'/game><game><path>../fora</path></game></gameList>'
            ),
        )
        self.a.catalogo('windows')
        d = self.a.itens[-1]['dados']
        self.assertEqual((d['problemas'], d['suspensas']), (1, 1))

    def test_copia_sem_duplicar(self):
        rel = self.a.rodar(self.args)
        doc = dict(
            esquema=1,
            origem='retrodata44',
            ultima=rel,
            completa=None,
            historico=[],
        )
        p = self.arq('userdata/' + h.LOG, h.serializar(doc))
        dest, _ = pc.importar(p, self.r)
        pc.importar(p, self.r)
        self.assertEqual(len(list(dest.parent.iterdir())), 1)
        completa, hist = h.anterior(p.read_bytes())
        self.assertEqual(completa, rel)
        self.assertEqual(len(hist), 1)
        p.write_bytes(b'{}')
        with self.assertRaises(ValueError):
            pc.importar(p, self.r)
        self.assertEqual(dest.read_bytes(), h.serializar(doc))

    def test_log_linux_ou_simulado(self):
        def criar(tv, p, r, rapido):
            return original(tv, p, r, rapido, sonda=lambda *x: '')

        original = h.Auditoria

        def medir():
            with (
                patch.object(h, 'Auditoria', criar),
                patch.object(
                    h.platform, 'machine', return_value='x86_64'
                ),
                patch.object(sys, 'platform', 'linux'),
            ):
                if os.name == 'posix':
                    return h.executar(tv, self.p, self.args, self.r)
                with (
                    patch.dict(
                        sys.modules,
                        {
                            'fcntl': SimpleNamespace(
                                flock=lambda *x: None,
                                LOCK_EX=1,
                                LOCK_NB=2,
                            )
                        },
                    ),
                    patch.object(os, 'O_DIRECTORY', 0, create=True),
                    patch.object(os, 'open', side_effect=abrir),
                ):
                    return h.executar(tv, self.p, self.args, self.r)

        original_open = os.open

        def abrir(p, *a, **kw):
            return original_open(
                self.p if p == self.d else p, *a, **kw
            )

        self.assertEqual(medir(), 1)
        log = self.d / h.LOG
        rel = pc.ler(log)[1]['ultima']
        self.args.rapido = True
        self.assertIn(medir(), [1, 3])
        self.assertEqual(pc.ler(log)[1]['completa'], rel)
        log.write_bytes(b'invalido')
        self.assertEqual(medir(), 2)
        self.assertEqual(log.read_bytes(), b'invalido')

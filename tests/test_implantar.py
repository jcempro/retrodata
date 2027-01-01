# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia.
"""Transporte simulado, reserva e escrita reais em área isolada."""

import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import alvo_44 as alvo  # noqa: E402
import arcade  # noqa: E402
import homologar_44 as h  # noqa: E402
import implantar as cli  # noqa: E402
import perfil_tv as tv  # noqa: E402


class Entrega(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = arcade.pacote(ROOT)

    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.r = Path(pasta.name).resolve()
        self.d = self.r / 'userdata'
        self.p = self.d / 'system'
        self.p.mkdir(parents=True)
        for n, b in [
            ('usr/share/batocera/batocera.version', b'44 x86'),
            (
                'proc/self/mountinfo',
                b'1 2 3 / /userdata rw - ext4 sda rw',
            ),
            ('userdata/' + tv.CONF, b'wifi.key=segredo\n'),
        ]:
            x = self.r / n
            x.parent.mkdir(exist_ok=True, parents=True)
            x.write_bytes(b)
        self.privado = self.r / 'teste.pyz'
        self.privado.write_bytes(self.b)
        self.ativo = False
        self.pacote = self.d / h.PACOTE
        self.servico = self.d / tv.SERVICO
        self.log = self.d / h.LOG
        self.ident = 'f' * 32

    def controle(self, acao):
        if acao != 'list':
            self.ativo = acao == 'enable'
        return self.ativo

    def executar(self, *args):
        self.log.parent.mkdir(parents=True, exist_ok=True)
        self.log.write_bytes(
            h.serializar(
                dict(
                    esquema=1,
                    origem='retrodata44',
                    historico=[],
                    completa=None,
                    ultima=dict(
                        id=self.ident,
                        utc='2027-01-01T10:00:00+00:00',
                        rapido=False,
                        pacote=h.sha(self.b),
                        resumo={'OK': 1},
                        reserva=None,
                        itens=[dict(codigo='servico', estado='OK')],
                    ),
                )
            )
        )
        return 0

    def instalar(self, fn=None):
        with (
            patch.object(
                h.platform, 'machine', return_value='x86_64'
            ),
            patch.object(sys, 'platform', 'linux'),
            patch.object(h, 'executar', fn or self.executar),
        ):
            return alvo.implantar(
                tv, h, self.r, self.b, self.privado, self.controle
            )

    def test_repetir(self):
        rec, _ = self.instalar()
        self.assertTrue(self.ativo and rec['reserva'])
        self.assertEqual(self.pacote.read_bytes(), self.b)
        self.ident = 'a' * 32
        self.assertIsNone(self.instalar()[0]['reserva'])

    def test_antigo(self):
        self.instalar()
        with self.assertRaisesRegex(ValueError, 'relatorio_antigo'):
            self.instalar()
        self.assertTrue(self.ativo)

    def test_rollback(self):
        with self.assertRaisesRegex(ValueError, 'homologacao'):
            self.instalar(lambda *x: 2)
        self.assertFalse(
            self.ativo
            or self.servico.exists()
            or self.pacote.exists()
        )

    def test_rollback_atualizacao(self):
        antes = self.b + b'\0'
        self.pacote.write_bytes(antes)
        self.servico.parent.mkdir()
        self.servico.write_bytes(h.servico(h.sha(antes)))
        self.ativo = True
        with self.assertRaises(ValueError):
            self.instalar(lambda *x: 2)
        self.assertEqual(self.pacote.read_bytes(), antes)
        self.assertEqual(
            self.servico.read_bytes(), h.servico(h.sha(antes))
        )
        self.assertTrue(self.ativo)

    def test_recusa_servico_terceiro(self):
        self.servico.parent.mkdir()
        self.servico.write_bytes(b'custom')
        with self.assertRaises(ValueError):
            self.instalar()
        self.assertFalse(self.pacote.exists())

    def test_destino(self):
        for n in [
            '--proxy',
            'pc/a',
            'x\nid',
            'pc@alvo',
            'pc\\pasta',
            'a;id',
            '',
        ]:
            with self.assertRaises(ValueError):
                cli.destino(n)
        with patch.object(cli, 'ssh', return_value='ssh'):
            args = cli.argumentos('192.168.0.2', False)
            self.assertIn('StrictHostKeyChecking=yes', args)
            self.assertIn('BatchMode=yes', args)

    def test_listagem(self):
        for b, ok in [
            (b'Outro;*\nRetrodata44;*\n', True),
            (b'Retrodata44;-\n', False),
        ]:
            with patch.object(
                alvo.subprocess,
                'run',
                return_value=SimpleNamespace(stdout=b),
            ):
                self.assertIs(alvo.controle('list'), ok)

    def test_transporte(self):
        rec, b = self.instalar()
        for via in ('SHARE', 'SSH'):
            p = SimpleNamespace(stdin=io.BytesIO())
            msgs = [dict(pronto='a' * 32)]
            if via == 'SSH':
                msgs.append(dict(enviar=True))
            msgs.extend(
                [
                    dict(instalando=via),
                    rec,
                    dict(dados=cli.base64.b64encode(b).decode()),
                ]
            )
            with patch.object(cli, 'receber', side_effect=msgs):
                self.assertEqual(
                    cli.publicar(
                        p,
                        self.p if via == 'SHARE' else None,
                        self.b,
                        self.r,
                    ),
                    0,
                )
            self.assertFalse(list(self.p.glob('*.tmp')))
            self.assertIn(
                b'"recuperar": '
                + (b'true' if via == 'SSH' else b'false'),
                p.stdin.getvalue(),
            )
        self.assertEqual(
            len(list((self.r / cli.pc.PASTA).iterdir())), 1
        )

    def test_troca(self):
        rec, b = self.instalar()
        with self.assertRaises(ValueError):
            cli.conferir(b + b' ', rec, h.sha(self.b))
        with self.assertRaises(ValueError):
            cli.conferir(b, rec, '0' * 64)
        with self.assertRaises(ValueError):
            cli.conferir(b, dict(rec, id='1' * 32), rec['pacote'])

    def test_sem_ativacao(self):
        with patch.object(self, 'controle', return_value=False):
            with self.assertRaisesRegex(ValueError, 'ativacao'):
                self.instalar()
        self.assertFalse(self.pacote.exists())

    def test_preflight(self):
        with (
            patch.object(os, 'access', return_value=True),
            patch.object(sys, 'platform', 'linux'),
            patch.object(
                alvo.platform, 'machine', return_value='x86_64'
            ),
        ):
            self.assertEqual(alvo.verificar(self.r), self.p)
            (
                self.r / 'usr/share/batocera/batocera.version'
            ).write_bytes(b'45')
            with self.assertRaises(ValueError):
                alvo.verificar(self.r)

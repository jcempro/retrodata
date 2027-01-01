# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia.
"""Testes de integridade do perfil de TV com partições simuladas."""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / 'system/configs/emulationstation'))
import perfil_tv as tv  # noqa: E402


class Perfil(unittest.TestCase):
    """Nenhuma prova escreve no boot real ou no acervo."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=RAIZ)
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name).resolve()
        self.conf = self.base / tv.CONF
        self.conf.parent.mkdir()
        self.inicial = (
            b'\xef\xbb\xbf# teste\r\nsom=2\r\nglobal.bezel=arte\r\n'
            b'global.bezel=outra\r\n'
        )
        self.conf.write_bytes(self.inicial)
        self.boot = self.base / tv.BOOT
        self.boot.write_bytes(b'# inicio\nfoo=bar\n')

    def test_instalar_repetir_desfazer(self):
        """Duas aplicações e reversão byte a byte, inclusive BOM."""
        plano, avisos, _ = tv.planejar(
            self.base, self.base, ['anime', 'xbrz']
        )
        self.assertFalse(avisos)
        self.assertEqual(self.inicial, self.conf.read_bytes())
        id_ = tv.aplicar(self.base, plano)
        novo = self.conf.read_bytes()
        self.assertTrue(
            novo.startswith(b'\xef\xbb\xbf# teste\r\nsom=2\r\n')
        )
        self.assertEqual(novo.count(b'global.bezel='), 1)
        self.assertIn(b'ps2.pcsx2_scaling=false', novo)
        self.assertIn(b'ps2.pcsx2_resolution=1', novo)
        self.assertIn(b'global.videomode=max-1920x1080', novo)
        self.assertIn(b'retrodata-anime', novo)
        self.assertNotIn(b'\n', novo.replace(b'\r\n', b''))
        self.assertIn(
            b'es.resolution=max-1920x1080', self.boot.read_bytes()
        )
        self.assertFalse(
            tv.planejar(self.base, self.base, ['anime', 'xbrz'])[0]
        )
        tv.restaurar(self.base, self.base, id_)
        self.assertEqual(self.inicial, self.conf.read_bytes())
        self.assertEqual(
            self.boot.read_bytes(), b'# inicio\nfoo=bar\n'
        )
        self.assertFalse((self.base / tv.destino('xbrz')).exists())
        self.assertIsNone(tv.restaurar(self.base, self.base, id_))

    def test_falha_intermediaria(self):
        """Mudança concorrente bloqueia escrita e reverte o início."""
        plano, *_ = tv.planejar(self.base, self.base, ['xbrz'])
        self.boot.write_bytes(b'alterado')
        with self.assertRaises(ValueError):
            tv.aplicar(self.base, plano)
        self.assertEqual(self.inicial, self.conf.read_bytes())
        self.assertEqual(self.boot.read_bytes(), b'alterado')
        self.assertFalse((self.base / tv.destino('xbrz')).exists())

    def test_boot_protegido(self):
        """Boot imutável permite ajustar userdata."""
        with patch.object(tv.os, 'access', return_value=False):
            plano, avisos, _ = tv.planejar(self.base, self.base, [])
        self.assertTrue(avisos)
        self.assertNotIn(tv.BOOT, plano)
        id_ = tv.aplicar(self.base, plano)
        self.conf.write_bytes(b'novo')
        with self.assertRaises(ValueError):
            tv.restaurar(self.base, self.base, id_)
        self.assertEqual(self.conf.read_bytes(), b'novo')

    def test_passes(self):
        """Exige todos os passes e respeita a raiz do preset."""
        p = self.base / 'sharpen/Anime4k.slangp'
        p.parent.mkdir()
        p.write_text('shaders = 1\nshader0 = "a.slang"\n')
        self.assertFalse(tv.disponivel('anime', self.base, self.base))
        (p.parent / 'a.slang').write_text('shader')
        self.assertTrue(tv.disponivel('anime', self.base, self.base))
        p.write_text('shaders = 1\nshader0 = "../../escape"\n')
        self.assertFalse(tv.disponivel('anime', self.base, self.base))

    def test_distribuicao(self):
        """O perfil versionado converge sem bloqueio global."""
        b = (RAIZ / tv.CONF).read_bytes()
        op = tv.opcoes(['anime', 'xbrz'])
        self.assertEqual(tv.mesclar(b, op, tv.ANTIGAS), b)
        for tipo in ('anime', 'xbrz'):
            self.assertEqual(
                (RAIZ / tv.destino(tipo)).read_bytes(),
                tv.preset(tipo),
            )
        for s, jogos in tv.ILUSTRADOS.items():
            xml = (RAIZ / 'roms' / s / 'gamelist.xml').read_text(
                'utf8'
            )
            for nome in jogos:
                self.assertIn(nome, xml)
        leve = tv.mesclar(b, tv.opcoes([]), tv.ANTIGAS)
        self.assertNotIn(b'shaderset=retrodata', leve)
        self.assertNotIn(b'gfxbackend=glcore', leve)
        self.assertIn(b'ps2.bezel=none', leve)
        self.assertEqual(tv.opcoes(['glsl'])['nes.gfxbackend'], 'gl')

    def test_conflito_por_jogo(self):
        """Uma janela de jogo antiga não deve vencer o perfil."""
        self.conf.write_text(
            'ps2["Area 51.iso"].bezel=default\n'
            'ps2["Area 51.iso"].pcsx2_ratio=Stretch\n'
            'ps2["Area 51.iso"].controls=outro\n'
            'nes.folder["/a"].retroarch.custom_viewport_x=400\n'
            'outro.ratio=16/9\n'
        )
        plano, *_ = tv.planejar(self.base, self.base, [])
        tv.aplicar(self.base, plano)
        texto = self.conf.read_text()
        self.assertIn('ps2["Area 51.iso"].bezel=none', texto)
        self.assertIn('51.iso"].pcsx2_ratio=Auto 4:3/3:2', texto)
        self.assertIn('51.iso"].controls=outro', texto)
        self.assertNotIn('custom_viewport', texto)
        self.assertIn('outro.ratio=16/9', texto)

    def test_pacote(self):
        """ZIP reproduzível, instalação e retorno da ponte."""
        sys.path.insert(0, str(RAIZ / 'scripts'))
        self.addCleanup(sys.path.pop, 0)
        import arcade

        pacote = self.base / 'exemplo.pyz'
        pacote.write_bytes(arcade.pacote(RAIZ))
        self.assertEqual(pacote.read_bytes(), arcade.pacote(RAIZ))
        plano, *_ = tv.planejar(
            self.base, self.base, ['anime', 'xbrz']
        )
        tv.integrar(self.base, pacote, plano)
        reserva = tv.aplicar(self.base, plano)
        for f in tv.ARCADE:
            self.assertTrue((self.base / f).is_file())
        novamente = {}
        tv.integrar(self.base, pacote, novamente)
        self.assertEqual(novamente, {})
        tv.restaurar(self.base, self.base, reserva)
        for f in tv.ARCADE:
            self.assertFalse((self.base / f).exists())
        self.assertEqual(self.inicial, self.conf.read_bytes())

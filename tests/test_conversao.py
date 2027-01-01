# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia.
"""Provas independentes das transformações e dos bloqueios."""

import hashlib
import io
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [
    str(ROOT / 'scripts'),
    str(ROOT / 'system/configs/emulationstation'),
]
import recompor as host  # noqa: E402
import retrodata_arcade as alvo  # noqa: E402


def pacote(membros):
    """ZIP estável com vetores sintéticos."""
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w') as z:
        for nome, valor in membros.items():
            z.writestr(zipfile.ZipInfo(nome), valor)
    return stream.getvalue()


def secao(nome, dados):
    """Registro observado no contêiner MVS."""
    return (
        nome.ljust(256, b'\0')
        + len(dados).to_bytes(4, 'little')
        + dados
    )


def item(nome, b):
    """Expectativa calculada dos bytes de referência."""
    from binascii import crc32

    return [
        nome,
        len(b),
        f'{crc32(b):08x}',
        hashlib.sha1(b).hexdigest(),
    ]


class Conversao(unittest.TestCase):
    """Todos os caminhos são privados e vazios no início do teste."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.p = self.base / 'entrada.zip'
        self.out = self.base / 'sessao.zip'

    def test_planos(self):
        """Pixel nos cantos e na segunda metade de dois sprites."""
        b = bytearray(256)
        b[0] = 0x21
        b[4] = 0x84
        b[255] = 0xF0
        esperado = bytearray(256)
        esperado[64] = 1
        esperado[66] = 2
        esperado[1] = 1
        esperado[3] = 2
        esperado[188:192] = b'\x80' * 4
        self.assertEqual(alvo.planos(b), esperado)
        with self.assertRaises(ValueError):
            alvo.planos(b[:-1])

    def test_mvs(self):
        """Separa componentes internos sem confiar no nome."""
        self.p.write_bytes(
            b'MVS\0'
            + secao(b'teste', pacote({'a': b'cpu'}))
            + secao(b'spr_usage', b'\x01')
            + secao(b'crom', b'\x11' * 128)
            + secao(b'vrom', b'voz')
            + secao(
                b'rominfo',
                b'FILENAME( teste, neogeo )\n'
                b'REGION( 3, SOUND1, 0 )\nROM( 0,0,3,0 )\n'
                b'REGION( 128, GFX3, 0 )\n'
                b'ROMX( 0,0,64,0,1,1 )\n'
                b'ROMX( 0,1,64,0,1,1 )\nEND\n',
            )
        )
        self.assertEqual(
            list(alvo.abrir_fonte(self.p)),
            [b'cpu', b'voz', b'\xff\0' * 32, bytes(64)],
        )

    def test_cp2_e_doador(self):
        """Apenas membros do DAT atravessam para o ZIP transitório."""
        d = self.base / 'origem.zip'
        d.write_bytes(pacote({'sub/b': b'b'}))
        self.p.write_bytes(
            b'CP2\0'
            + secao(
                b'alias',
                pacote({'b/a': b'a', '../sobrando': b'inativo'}),
            )
            + b'cache'
        )
        fontes = [['', alvo.sha(self.p)], [d.name, alvo.sha(d)]]
        receita = [fontes, [item('a1', b'a'), item('b1', b'b')]]
        alvo.montar(self.base, self.p, receita, self.out)
        with zipfile.ZipFile(self.out) as z:
            self.assertEqual(z.namelist(), ['a1', 'b1'])
            self.assertEqual(z.read('b1'), b'b')
        self.assertEqual(alvo.sha(d), fontes[1][1])
        self.assertFalse((self.base / 'sobrando').exists())
        d.write_bytes(b'outro')
        with self.assertRaises(ValueError):
            alvo.montar(
                self.base, self.p, receita, self.base / 'erro.zip'
            )

    def test_recusa(self):
        """Recusa membro externo, colisão e segundo hash errado."""
        self.p.write_bytes(pacote({'ok': b'a'}))
        fontes = [['', alvo.sha(self.p)]]
        for membro in ('../x', 'C:teste', '/abs', 'x\\y'):
            with self.assertRaises(ValueError):
                alvo.montar(
                    self.base,
                    self.p,
                    [fontes, [item(membro, b'a')]],
                    self.out,
                )
        with self.assertRaises(ValueError):
            alvo.montar(
                self.base,
                self.p,
                [fontes, [item('A', b'a'), item('a', b'a')]],
                self.out,
            )
        errado = item('a', b'a')
        errado[3] = '0' * 40
        with self.assertRaises(ValueError):
            alvo.montar(
                self.base, self.p, [fontes, [errado]], self.out
            )

    def test_sem_inferencia_por_nome(self):
        """Só desempata variantes completas e conserva componentes."""
        a, b = (1, 'aa'), (2, 'bb')
        linhas = [
            ('jogo', None, [['a', *a], ['b', *b]], {a, b}),
            ('clone', None, [['a', *a], ['b', *b]], {a, b}),
        ]
        self.assertIsNone(host.identificar('nome', {a, b}, linhas))
        self.assertEqual(
            host.identificar('clone', {a, b}, linhas)[0], 'clone'
        )
        self.assertIsNone(host.identificar('jogo', {b}, linhas))
        self.assertEqual(
            host.completar({a, b}, {a}, {b: {'z', 'a'}}), ['a']
        )
        with self.assertRaises(ValueError):
            host.completar({a, b}, {a}, {b: set()})

    def test_xml_corrente(self):
        """O XML 0.289 explicita os valores negativos no DTD."""
        with zipfile.ZipFile(self.p, 'w') as z:
            z.writestr(
                'mame0289.xml',
                '<mame>'
                + ''.join(
                    f'<machine name="{n}" isbios="{b}" '
                    'isdevice="no" runnable="yes">'
                    f'<rom name="a" size="42" crc="01234567"/>{d}'
                    '<driver status="good"/></machine>'
                    for n, b, d in [
                        ('ok', 'no', ''),
                        ('placa', 'yes', ''),
                        ('disco', 'no', '<disk/>'),
                    ]
                )
                + '</mame>',
            )
        self.assertEqual(
            [r[0] for r in host.atual(self.p, {(42, '01234567')})],
            ['ok'],
        )

    def test_suporte(self):
        """Uma BIOS inválida não habilita o jogo."""
        from xml.etree import ElementTree as ET

        pasta = self.base / 'roms/fbneo'
        pasta.mkdir(parents=True)
        p = pasta / 'Placa.zip'
        p.write_bytes(pacote({'chip': b'abc'}))
        dat = ET.fromstring(
            '<datafile><game name="placa" runnable="no">'
            '<rom size="3" crc="352441c2" '
            'sha1="a9993e364706816aba3e25717850c26c9cd0d89d"/>'
            '</game></datafile>'
        )
        self.assertEqual(
            host.suportes(self.base, dat, alvo),
            {'placa': ['placa', p.name, alvo.sha(p)]},
        )
        p.write_bytes(pacote({'chip': b'abd'}))
        self.assertFalse(host.suportes(self.base, dat, alvo))
        p.write_bytes(b'PK')
        self.assertFalse(host.suportes(self.base, dat, alvo))

    def test_tabelas(self):
        """Variantes concorrentes impedem a seleção parcial."""
        a, b, c, d = (4096, 'a'), (4096, 'b'), (4096, 'c'), (32, 'd')
        r = ('j', None, [['a', *a]], {a, b, c, d})
        self.assertEqual(host.identificar('outro', {a, b, c}, [r]), r)
        self.assertIsNone(host.identificar('outro', {a, b, d}, [r]))
        self.assertIsNone(
            host.identificar('outro', {a, b, c}, [r, ('k', *r[1:])])
        )

    def test_repeticao(self):
        """Dois slots só compartilham um bloco se o DAT provar."""
        self.p.write_bytes(pacote({'unico': b'abc'}))
        fontes = [['', alvo.sha(self.p)]]
        dados = [item('a', b'abc'), item('b', b'abc')]
        alvo.montar(self.base, self.p, [fontes, dados], self.out)
        for i in dados:
            i[3] = None
        with self.assertRaises(ValueError):
            alvo.montar(
                self.base,
                self.p,
                [fontes, dados],
                self.base / 'repetido.zip',
            )

    def test_truncado(self):
        """Um comprimento falso não deve alocar memória sem limite."""
        self.p.write_bytes(b'MVS\0' + bytes(256) + b'\xff' * 4)
        with self.assertRaises(ValueError):
            list(alvo.abrir_fonte(self.p))

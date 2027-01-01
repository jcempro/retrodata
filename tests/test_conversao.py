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
        local = ROOT / '.retrodata-local'
        self.temp = tempfile.TemporaryDirectory(
            dir=local if local.is_dir() else ROOT
        )
        self.addCleanup(host.limpar_temporario, self.temp)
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

    def test_bancos_separados_e_invertidos(self):
        """Confere conteúdo, repetição e recusa de hash errado."""
        a, b = bytes(range(64)), bytes(range(64, 128))
        self.p.write_bytes(pacote({'chip': a + b}))
        fonte = [['', alvo.sha(self.p)]]
        itens = [item('a', a), item('b', b), item('troca', b + a)]
        for arq in (self.out, self.base / 'novo.zip'):
            alvo.montar(self.base, self.p, [fonte, itens], arq)
            with zipfile.ZipFile(arq) as z:
                self.assertEqual(z.read('a'), a)
                self.assertEqual(z.read('b'), b)
                self.assertEqual(z.read('troca'), b + a)
        self.assertEqual(alvo.sha(self.out), alvo.sha(arq))
        self.assertEqual(alvo.sha(self.p), fonte[0][1])
        itens[0][-1] = '0' * 40
        with self.assertRaisesRegex(ValueError, 'SHA-1'):
            alvo.montar(
                self.base,
                self.p,
                [fonte, itens],
                self.base / 'errado.zip',
            )

    def test_bancos_graficos_de_dois_chips(self):
        a, b, c, d = (bytes([i]) * (1 << 20) for i in range(4))
        self.p.write_bytes(pacote({'um': a + b, 'dois': c + d}))
        esperado = [a + c, b + d]
        chaves = set(map(alvo.crc, esperado))
        self.assertEqual(
            list(alvo.ajustados(self.p, chaves)), esperado
        )
        self.assertEqual(
            list(alvo.ajustados(self.p, {(32, '00')})), []
        )

    def test_bios_fba(self):
        """Recusa BIOS com nome esperado e dados incorretos."""
        (self.base / 'bios').mkdir()
        p = self.base / 'bios/neogeo.zip'
        p.write_bytes(pacote({'asia-s3.rom': bytes(131072)}))
        self.assertFalse(host.bios_fba(self.base))

    def test_cp2_orcamento_zip(self):
        """Um cache não fornece chips, mesmo com cabeçalho de ZIP."""
        self.p.write_bytes(
            b'CP2\0'
            + secao(b'jogo', pacote({'a': b'a'}))
            + secao(b'cache', pacote({'b': b'b'}))
        )
        self.assertEqual(list(alvo.abrir_fonte(self.p)), [b'a'])

    def test_clone_exige_diferenca_inteira(self):
        """Aceita documento e recusa programas de outra versão."""
        a, b, c = map(alvo.crc, (b'unico', b'comum', b'outro'))
        for extra, esperado in [
            ({'readme.html': b'info'}, True),
            ({'extra.bin': b'programa'}, False),
        ]:
            self.p.write_bytes(pacote({'cpu': b'unico', **extra}))
            presentes = {
                alvo.crc(x) for x in alvo.abrir_fonte(self.p)
            }
            self.assertEqual(
                host.split_integro(
                    self.p, presentes, {a}, {a, b}, 'fbneo'
                ),
                esperado,
            )
            self.assertFalse(
                host.split_integro(
                    self.p, presentes, {a, c}, {a, b, c}, 'fbneo'
                )
            )

    def test_clone_ambiguo(self):
        """Recusa candidatos com a mesma diferença de chips."""
        pasta = self.base / 'roms/fbneo'
        pasta.mkdir(parents=True)
        nome = './teste.zip'
        (pasta / nome).write_bytes(pacote({'cpu': b'unico'}))
        a, b = map(alvo.crc, (b'unico', b'comum'))
        jogos = {
            'pai': ('pai', None, [], {b}),
            'j': ('j', None, [], {a, b}),
        }
        pais = {'j': 'pai'}
        args = (
            self.base,
            'fbneo',
            pais,
            jogos,
            {a: {nome}},
            {nome: {a}},
            {nome},
        )
        self.assertEqual(
            host.variantes_split(*args), {nome: [jogos['j']]}
        )
        pais['k'] = 'pai'
        jogos['k'] = ('k', None, [], {a, b})
        self.assertFalse(host.variantes_split(*args))

    def test_bios_neo_geo_na_sessao_fba(self):
        tmp = self.base / 'tmp'
        tmp.mkdir()
        pasta = self.base / 'userdata/bios'
        pasta.mkdir(parents=True)
        bios = pasta / 'neogeo.zip'
        bios.write_bytes(pacote({'chip': b'dados'}))
        mapa = {'neogeo': alvo.sha(bios)}
        alvo.suporte(self.base, 'fbalpha', 'neogeo', mapa, tmp)
        self.assertEqual(alvo.sha(tmp / bios.name), mapa['neogeo'])
        bios.write_bytes(b'alterado')
        with self.assertRaises(ValueError):
            alvo.suporte(self.base, 'fbalpha', 'neogeo', mapa, tmp)

    def test_bios_padrao_mame(self):
        """Só exclui membros pertencentes à opção inativa."""
        from xml.etree import ElementTree as ET

        g = ET.fromstring(
            '<machine><biosset name="a"/><biosset name="b"/>'
            '<rom name="jogo"/><rom name="um" bios="a"/>'
            '<rom name="dois" bios="b"/></machine>'
        )
        roms = g.findall('rom')
        self.assertEqual(host.bios_padrao(g, roms), roms[:2])
        g[1].set('default', 'yes')
        self.assertEqual(
            host.bios_padrao(g, roms), [roms[0], roms[2]]
        )
        self.assertFalse(host.bios_padrao(g, roms[:2]))
        g[0].set('default', 'yes')
        self.assertFalse(host.bios_padrao(g, roms))

    def test_cp2_preserva_variante(self):
        """O pai completo não substitui a variante."""
        self.p.write_bytes(
            b'CP2\0'
            + secao(b'filho', pacote({'cpu': b'local'}))
            + secao(b'pai', pacote({'cpu': b'outro'}))
        )
        opcoes = [('pai',), ('filho',)]
        self.assertEqual(
            host.filtrar_cp2(self.p, 'filho', opcoes), [('filho',)]
        )
        self.assertFalse(
            host.filtrar_cp2(self.p, 'filho', opcoes[:1])
        )

    def test_saldo_preserva_anterior_e_recusa_colisao(self):
        """Processa duas vezes sem duplicar ou trocar a receita."""
        import saldo_arcade

        pasta = self.base / 'roms/fbneo'
        pasta.mkdir(parents=True)
        arquivo = pasta / 'jogo.zip'
        arquivo.write_bytes(pacote({'a': b'exemplo'}))
        k = alvo.sha(arquivo)
        mapa = {
            'rotas': {'antes': [['x']]},
            'receitas': {'antes': []},
        }
        novo = ['fbneo', 'jogo', 'zip', None, 'montagem']
        anterior = {'./jogo.zip': 'pendente', './a.zip': ['x']}
        propostas = {'./jogo.zip': novo, './a.zip': ['y']}
        fontes = {k: [novo[:4]]}
        receitas = {
            k: novo[:2] + [[['', k]], [item('a', b'exemplo')]]
        }

        def aplicar(base):
            return saldo_arcade.incorporar(
                self.base, mapa, base, propostas, fontes, receitas
            )

        atual = aplicar(anterior)
        self.assertEqual(atual['./a.zip'], ['x'])
        self.assertEqual(aplicar(atual), atual)
        self.assertEqual(len(mapa['rotas']), 2)
        self.assertEqual(mapa['rotas']['antes'], [['x']])
        with self.assertRaises(ValueError):
            aplicar(anterior)

    def test_cp2_pai(self):
        """O segundo ZIP fornece chips sem abrir caminhos internos."""
        self.p.write_bytes(
            b'CP2\0'
            + secao(b'variante', pacote({'programa': b'local'}))
            + secao(b'pai', pacote({'../arte': b'grafico'}))
            + secao(b'cache', pacote({'outro': b'inativo'}))
        )
        self.assertEqual(
            list(alvo.abrir_fonte(self.p)), [b'local', b'grafico']
        )
        itens = [item('p', b'local'), item('g', b'grafico')]
        fonte = [['', alvo.sha(self.p)]]
        alvo.montar(self.base, self.p, [fonte, itens], self.out)
        with zipfile.ZipFile(self.out) as z:
            self.assertEqual(z.namelist(), ['p', 'g'])
            self.assertEqual(z.read('g'), b'grafico')
        self.assertFalse((self.base / 'arte').exists())

    def test_cp2_recusa_pai_invalido(self):
        cab = b'CP2\0' + secao(b'v', pacote({'a': b'a'}))
        for bloco in (
            secao(b'../pai', pacote({'b': b'b'})),
            secao(b'pai', b'bytes'),
            secao(b'pai', pacote({'b': b'b'}))[:-4],
            b'pai',
        ):
            self.p.write_bytes(cab + bloco)
            with self.assertRaises((ValueError, zipfile.BadZipFile)):
                list(alvo.abrir_fonte(self.p))

    def test_limites_zip_conjuntos(self):
        """Limita o total de bytes e membros dos dois ZIPs."""
        for saldo in ([1, 10], [10, 3]):
            dados = pacote({'chip': b'aa'})
            list(alvo.membros_zip(io.BytesIO(dados), saldo))
            with self.assertRaises(ValueError):
                list(alvo.membros_zip(io.BytesIO(dados), saldo))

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

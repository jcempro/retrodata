# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia.
"""Ensaios locais dos gatilhos sem emulador, rede ou acervo real."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / 'scripts'))
import automatizar as auto  # noqa: E402
import retrodata_arcade as rt  # noqa: E402


class Gatilhos(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(dir=RAIZ)
        self.addCleanup(d.cleanup)
        self.raiz = Path(d.name).resolve()
        self.args = SimpleNamespace(
            observar=True, aplicar=True, forcar=False, estabilizar=0
        )
        self.rom = self.criar(
            'userdata/roms/fbneo/Jogo.zip', b'dados'
        )
        self.criar('usr/share/batocera/batocera.version', b'44')
        self.criar(
            rt.ES + '/arcade-44.json', b'{"versao":44,"rotas":{}}'
        )
        (self.raiz / 'tmp').mkdir()
        self.log = self.raiz / rt.LOG

    def criar(self, nome, dados):
        p = self.raiz / nome
        p.parent.mkdir(exist_ok=True, parents=True)
        p.write_bytes(dados)
        return p

    def test_mudancas(self):
        a = dict(
            acervo='1',
            mapa='2',
            relatorio='3',
            instalador='4',
            pacote='5',
        )
        self.assertEqual(auto.decidir(a, a), 'sem mudança')
        self.assertEqual(auto.decidir(a, a, True), 'recalcular')
        for k in a:
            b = {**a, k: 'x'}
            custo = (
                'empacotar'
                if k in ('pacote', 'instalador')
                else 'recalcular'
            )
            self.assertEqual(auto.decidir(a, b), custo)

    def test_mudanca_durante_publicacao(self):
        pacote = self.criar(auto.PYZ, b'original')
        with (
            patch.object(auto.arcade, 'pacote', return_value=b'novo'),
            patch.object(
                auto, 'marcas', return_value={'acervo': 'outro'}
            ),
        ):
            with self.assertRaises(ValueError):
                auto.atualizar(self.raiz, {}, 'empacotar')
        self.assertEqual(pacote.read_bytes(), b'original')
        self.assertFalse((self.raiz / auto.ESTADO).exists())

    def test_perda(self):
        a = {
            'rotas': {'h': [['core1'], ['core2']]},
            'receitas': {'h': []},
        }
        for b in (
            {'rotas': {}},
            {'rotas': {'h': [['core1']]}},
            {'rotas': a['rotas'], 'receitas': {}},
        ):
            with self.assertRaises(ValueError):
                auto.cobertura(a, b)
        auto.cobertura(a, a)

    def test_reversao(self):
        a = self.criar('a', b'1')
        b = self.criar('b', b'concorrente')
        with self.assertRaises(ValueError):
            auto.publicar(
                self.raiz, dict(a=b'2', b=b'4'), dict(a=b'1', b=b'3')
            )
        self.assertEqual(a.read_bytes(), b'1')
        self.assertEqual(b.read_bytes(), b'concorrente')

    def test_trava(self):
        with auto.trava(self.raiz):
            with (
                self.assertRaises(RuntimeError),
                auto.trava(self.raiz),
            ):
                self.fail('segundo monitor admitido')
        with auto.trava(self.raiz):
            pass

    def test_instabilidade(self):
        with (
            patch.object(
                auto, 'plano', return_value=({}, 'recalcular')
            ),
            patch.object(auto, 'marcas', return_value={'nova': 1}),
            patch.object(auto, 'atualizar') as enviar,
        ):
            with self.assertRaises(ValueError):
                auto.ciclo(self.raiz, self.args, {})
            enviar.assert_not_called()

    def test_fila(self):
        prefixo = auto.LOCAL + 'entrada/nes/media/'
        imagem = b'\x89PNG\r\n\x1a\nconteudo'
        self.criar(prefixo + 'uma.png', imagem)
        self.criar(prefixo + 'outra.png', imagem)
        xml = self.criar(
            'roms/nes/gamelist.xml',
            b'<gameList><game><path>./r.nes</path><name>Jogo</name></game></gameList>',
        )
        antes = xml.read_bytes()
        vistas = {}
        with (
            patch.object(
                auto, 'plano', return_value=({}, 'sem mudança')
            ),
            patch.object(auto, 'triagem', wraps=auto.triagem) as t,
        ):
            for _ in range(2):
                self.assertEqual(
                    auto.ciclo(self.raiz, self.args, vistas), 0
                )
            self.assertEqual(t.call_count, 1)
            self.criar(prefixo + 'nova.png', imagem + b'x')
            self.assertEqual(
                auto.ciclo(self.raiz, self.args, vistas), 0
            )
            self.assertEqual(t.call_count, 2)
        dados = json.loads(
            (self.raiz / auto.LOCAL / 'triagem-nes.json').read_bytes()
        )
        self.assertEqual(
            dados['resumo'], {'novo': 2, 'repetido-na-entrada': 1}
        )
        self.assertEqual(xml.read_bytes(), antes)
        self.assertFalse((xml.parent / 'media').exists())

    def test_pacote_sem_ler_jogos(self):
        anterior = self.criar(auto.PYZ, b'ruim')
        marca = dict(
            acervo='a',
            mapa='b',
            relatorio='c',
            instalador='d',
            pacote='e',
        )
        with (
            patch.object(auto.arcade, 'pacote', return_value=b'novo'),
            patch.object(auto.arcade, 'rotas') as auditoria,
            patch.object(auto, 'marcas', return_value=marca),
        ):
            auto.atualizar(self.raiz, marca, 'empacotar')
            auditoria.assert_not_called()
        self.assertEqual(anterior.read_bytes(), b'novo')
        salvo = json.loads((self.raiz / auto.ESTADO).read_bytes())
        self.assertEqual(salvo['pacote'], auto.digest(anterior))

    def test_aviso_nucleo(self):
        self.criar(
            rt.ES + '/arcade-44.json',
            json.dumps(
                {
                    'versao': 44,
                    'rotas': {
                        rt.sha(self.rom): [
                            ['fbneo', 'jogo', 'zip', None]
                        ]
                    },
                }
            ).encode(),
        )
        with patch.object(
            rt.subprocess,
            'run',
            return_value=SimpleNamespace(returncode=0),
        ):
            self.assertEqual(
                rt.executar(
                    self.raiz, self.rom, ['-system', 'fbneo']
                ),
                0,
            )
        self.assertIn('fbneo sem .so ou .info', self.log.read_text())

    def test_registro(self):
        with patch.object(
            rt.subprocess,
            'run',
            return_value=SimpleNamespace(returncode=7),
        ) as run:
            for _ in range(2):
                self.assertEqual(
                    rt.executar(
                        self.raiz, self.rom, ['-system', 'fbneo']
                    ),
                    7,
                )
            self.assertEqual(run.call_count, 2)
        itens = json.loads(self.log.read_bytes())['eventos']
        self.assertEqual(len(itens), 1)
        self.assertEqual(itens[0]['retorno'], 7)
        self.assertIn('SHA-256', itens[0]['avisos'][0])

    def test_limite_e_corrupcao(self):
        self.criar(
            rt.LOG,
            json.dumps({'versao': 1, 'eventos': [{}] * 128}).encode(),
        )
        rt.registrar(self.raiz, self.rom, 'mame', 4, [])
        self.assertEqual(
            len(json.loads(self.log.read_bytes())['eventos']), 128
        )
        self.log.write_bytes(b'invalido')
        with patch.object(
            rt.subprocess,
            'run',
            return_value=SimpleNamespace(returncode=0),
        ):
            self.assertEqual(
                rt.executar(
                    self.raiz, self.rom, ['-system', 'fbneo']
                ),
                0,
            )
        self.assertEqual(self.log.read_bytes(), b'invalido')

    def test_simulacao(self):
        self.criar(
            'userdata/roms/fbneo/gamelist.xml',
            b'<gameList><game><path>./Jogo.zip</path></game></gameList>',
        )
        with patch.object(rt.subprocess, 'run') as run:
            self.assertEqual(rt.verificar(self.raiz), 3)
            run.assert_not_called()
        self.assertFalse(self.log.exists())

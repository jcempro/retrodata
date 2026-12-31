# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso sob licença, sem garantia.
"""Casos isolados, sem rede e sem executar os jogos."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from acervo import aplicar, argumentos, executar
from catalogo import Catalogo, filho
from midias import digest, planejar


class TestAcervo(unittest.TestCase):
    """Monta uma raiz descartável para cada cenário."""

    def setUp(self):
        """Dois arquivos iguais em pastas distintas e um jogo com caracteres XML."""
        base = Path(__file__).resolve().parents[1] / '.retrodata-local'
        base.mkdir(exist_ok=True)
        tmp = tempfile.TemporaryDirectory(dir=base)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root/'config').mkdir()
        (self.root/'config/fontes.json').write_text('{"versao":1,"jogos":[]}')
        self.d = self.root/'roms/nes'
        self.a = self.d/'media/image/a.png'
        self.b = self.d/'media/extras/b.png'
        for p in [self.a, self.b]:
            p.parent.mkdir(parents=True)
            p.write_bytes(b'\x89PNG\r\n\x1a\nabc')
        self.xml = self.d/'gamelist.xml'
        self.xml.write_bytes(b'\xef\xbb\xbf<gameList><!-- ok -->\r\n<game id="23"><name>A &amp; B</name>'
            b'<path>./a.zip</path><image>./media/image/a.png</image>'
            b'<mix>./media/image/a.png</mix><extra1>./media/extras/b.png</extra1>'
            b'<releasedate>2004/02/29</releasedate></game></gameList>')

    def test_repeticao(self):
        """Verifica fidelidade, uso compartilhado e ausência de alteração na simulação."""
        antes = self.xml.read_bytes()
        self.assertEqual(executar(self.root, argumentos(['--midias'])), 1)
        self.assertEqual(self.xml.read_bytes(), antes)
        args = argumentos(['--midias', '--aplicar'])
        self.assertEqual(executar(self.root, args), 1)
        self.assertEqual(self.xml.read_bytes(), antes.replace(b'2004/02/29', b'20040229T000000')
                         .replace(b'extras/b.png', b'image/a.png'))
        self.assertEqual(executar(self.root, args), 0)
        self.assertTrue(self.b.exists())

    def test_colisao_e_sistemas(self):
        """Mesmo tamanho e nome parecido não constituem identidade."""
        self.b.write_bytes(self.b.read_bytes()[:-1]+b'X')
        self.assertFalse(planejar(self.d, Catalogo(self.xml.read_bytes()), [])[0])
        import shutil
        outra = self.d.parent/'snes'
        shutil.copytree(self.d, outra)
        executar(self.root, argumentos(['--midias','--aplicar']))
        self.assertEqual((outra/'gamelist.xml').read_bytes(), self.xml.read_bytes())
        self.assertTrue((outra/'media/extras/b.png').is_file())

    def test_fronteira_e_dtd(self):
        """Entradas inseguras e ausências impedem alteração parcial."""
        for path in ['../x', 'C:/x', '/x', 'a/.git/b']:
            with self.assertRaises(ValueError):
                filho(self.d, path)
        with self.assertRaises(ValueError):
            Catalogo(b'<!DOCTYPE gameList><gameList/>')
        self.b.unlink()
        antes = self.xml.read_bytes()
        with self.assertRaises(ValueError):
            executar(self.root, argumentos(['--midias','--aplicar']))
        self.assertEqual(antes, self.xml.read_bytes())

    def test_rollback(self):
        """Uma edição concorrente no segundo destino reverte a primeira troca."""
        import acervo
        original = acervo.gravar
        def falhar(p, dados, antes):
            if p == self.b:
                raise OSError('falha de teste')
            original(p, dados, antes)
        antes = self.xml.read_bytes()
        with patch('acervo.gravar', side_effect=falhar), self.assertRaises(OSError):
            aplicar(self.root, [(self.xml, antes, b'x'), (self.b, self.b.read_bytes(), b'y')], [], [], [])
        self.assertEqual(self.xml.read_bytes(), antes)

    def test_concorrencia(self):
        """Mudança após a eleição invalida o plano antes do efeito."""
        h = digest(self.a)
        self.b.write_bytes(b'alterado')
        with self.assertRaises(ValueError):
            aplicar(self.root, [(self.xml,self.xml.read_bytes(),b'x')], [], [], [(self.b,self.a,h)])

    def test_reserva(self):
        """Referencia histórica protege o arquivo desvinculado e o Git protege rastreados."""
        with patch('acervo.rastreados', return_value=set()):
            (self.d/'antigo.xml').write_text('<image>./media/extras/b.png</image>')
            args = argumentos(['--recolher','--aplicar'])
            executar(self.root,args)
            self.assertTrue(self.b.exists())
            (self.d/'antigo.xml').unlink()
            with patch('acervo.rastreados', return_value={self.b}):
                self.assertEqual(executar(self.root,args),0)
            executar(self.root,args)
            self.assertFalse(self.b.exists())
            self.assertEqual(next(self.root.glob('.retrodata-local/*/roms/nes/media/extras/b.png')).read_bytes(),
                             self.a.read_bytes())
            self.assertEqual(executar(self.root,args),0)


    def test_titulo_e_edicao(self):
        """Um TXT sem vínculo de identidade não completa outro jogo."""
        txt = self.d/'metadata.txt'
        txt.write_text('collection: nes\ngame: A & B\nfile: ./a.zip\n'
                       'developer: A & B\nx-id: 23\n',encoding='utf-8')
        (self.d/'a.zip').touch()
        args = argumentos(['--completar','--aplicar'])
        executar(self.root, args)
        self.assertIn(b'<developer>A &amp; B</developer>', self.xml.read_bytes())
        self.assertEqual(executar(self.root, args),0)
        txt.write_text('collection: nes\ngame: A & B\nfile: ./a.zip\n'
                       'publisher: Outro\nx-id: 42\n',encoding='utf-8')
        self.assertEqual(executar(self.root, args),0)

    def test_steam(self):
        """Sem conexão, testa formatos regionais e resposta parcial do fornecedor."""
        from consultar_steam import data_steam
        d = {'coming_soon':False,'date':'Apr 17, 2025'}
        payload = {'1':{'success':True,'data':{'release_date':d}}}
        self.assertEqual(data_steam(payload,'1'),'2025-04-17')
        d['date'] = '17 Apr, 2025'
        self.assertEqual(data_steam(payload,'1'),'2025-04-17')
        d['date'] = '2025'
        with self.assertRaises(ValueError):
            data_steam(payload,'1')

    def test_fonte_sem_cache(self):
        """O modo offline ignora lacunas e o segundo lote reutiliza a evidência."""
        cfg = self.root/'config/fontes.json'
        url = 'https://store.steampowered.com/app/1/'
        cfg.write_text(json.dumps({'versao': 1, 'jogos': [
            {'sistema':'nes', 'id':'23', 'titulo':'A & B', 'origem':url}]}))
        self.xml.write_bytes(self.xml.read_bytes().replace(
            b'<releasedate>2004/02/29</releasedate>', b''))
        with patch('consultar_steam.consultar', return_value='2025-04-17') as api:
            self.assertEqual(executar(self.root, argumentos([])), 0)
            api.assert_not_called()
            args = argumentos(['--consultar-steam','--aplicar'])
            self.assertEqual(executar(self.root,args), 2)
            self.assertIn(b'<releasedate>20250417T000000</releasedate>', self.xml.read_bytes())
            self.assertEqual(executar(self.root,args), 0)
            api.assert_called_once_with(url)

    def test_referencia_estruturada(self):
        """CDATA em extensão do provedor protege o arquivo original."""
        self.xml.write_bytes(self.xml.read_bytes().replace(b'</game>',
            b'<custom><![CDATA[./media/extras/b.png]]></custom></game>'))
        with patch('acervo.rastreados',return_value=set()):
            executar(self.root, argumentos(['--recolher','--aplicar']))
        self.assertTrue(self.b.is_file())

    def test_entrada(self):
        """Detecta repetição na origem, no acervo e colisão com conteúdo diferente."""
        from entrada import comparar
        base = self.root/'.retrodata-local/entrada/nes/media'
        outro = base/'extras'
        outro.mkdir(parents=True)
        (base/'image').mkdir()
        (outro/'x.png').write_bytes(self.a.read_bytes())
        (outro/'y.png').write_bytes(self.a.read_bytes()+b'y')
        (outro/'z.png').write_bytes(self.a.read_bytes()+b'y')
        (base/'image/a.png').write_bytes(self.a.read_bytes()+b'w')
        self.assertEqual([i['acao'] for i in comparar(self.root,'nes')],
                         ['reutilizar','novo','repetido-na-entrada','colisao-de-nome'])
        self.assertFalse((self.d/'media/extras/y.png').exists())

    def test_vinculo_versionado(self):
        """Uma instalação sem ignorados mantém a mídia que já tinha no Git."""
        mapa, _, _ = planejar(self.d, Catalogo(self.xml.read_bytes()), [], rastreados={self.b})
        self.assertEqual(mapa, {'./media/image/a.png':'./media/extras/b.png'})

    def test_formato(self):
        """Uma colisão nunca substitui uma imagem previamente existente."""
        self.a.write_bytes(b'\xff\xd8\xff\xe0exemplo')
        novo = self.a.with_suffix('.jpg')
        novo.write_bytes(b'nao sobrescrever')
        args = argumentos(['--formatos','--aplicar'])
        with self.assertRaises(ValueError):
            executar(self.root, args)
        self.assertEqual(novo.read_bytes(),b'nao sobrescrever')
        novo.unlink()
        executar(self.root, args)
        self.assertEqual(novo.read_bytes(),self.a.read_bytes())
        self.assertEqual(executar(self.root, args),0)

    def test_derivados(self):
        """O primeiro campo CSV muda sem perda de aspas, BOM ou CRLF."""
        (self.d/'a.zip').touch()
        csv = self.d/'nes_gamestick.csv'
        antigo = b'\xef\xbb\xbf"b.zip","A & B","A & B","nes",\r\n'
        csv.write_bytes(antigo)
        executar(self.root, argumentos(['--aplicar']))
        self.assertEqual(csv.read_bytes(), antigo.replace(b'b.zip',b'a.zip'))


if __name__ == '__main__':
    unittest.main()

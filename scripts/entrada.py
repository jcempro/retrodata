# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso sob licença, sem garantia.
"""Barreira de leitura para o importador. Retorna 3 em duplicidade ou conflito."""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

from catalogo import Catalogo, exigir, filho
from midias import arquivos, digest, formato


def comparar(raiz, sistema):
    """Classifica arquivos recebidos por sistema e conteúdo, sem publicar nada."""
    exigir(sistema and '/' not in sistema and '\\' not in sistema, 'sistema inválido')
    pasta = filho(raiz, 'roms/' + sistema)
    cat = Catalogo(filho(pasta, 'gamelist.xml').read_bytes())
    ativos = {c[2] for c in cat.campos if c[2].startswith('./media/')}
    entrada = filho(raiz, '.retrodata-local/entrada/' + sistema)
    novos = sorted(arquivos(entrada))
    exigir(novos, 'nenhuma mídia reconhecida na entrada')
    tamanhos = {t for _, t in novos}
    existentes = defaultdict(list)
    nomes = set()
    for nome, tamanho in arquivos(pasta):
        nomes.add(nome.casefold())
        if tamanho in tamanhos:
            existentes[digest(pasta / nome)].append(nome)
    lote = {}
    for nome, tamanho in novos:
        p = entrada / nome
        h = digest(p)
        iguais = sorted(existentes[h], key=lambda n: (n not in ativos, n))
        alvo = None
        if not tamanho or formato(p) != p.suffix.lower().replace('.jpeg', '.jpg'):
            acao = 'revisar-formato'
        elif iguais:
            alvo = iguais[0]
            acao = 'reutilizar' if alvo in ativos else 'revisar-historico'
        elif h in lote:
            acao, alvo = 'repetido-na-entrada', lote[h]
        elif nome.casefold() in nomes:
            acao = 'colisao-de-nome'
        else:
            acao = 'novo'
            lote[h] = nome
            nomes.add(nome.casefold())
        yield dict(sistema=sistema, entrada=nome, acao=acao, destino=alvo, sha256=h)


def importar(raiz, sistema, itens, aplicar=False):
    """Consome o manifesto do scraper e preenche papéis ausentes sem sobrescrever."""
    from acervo import transacao
    from catalogo import acrescentar
    import re

    base = filho(raiz, '.retrodata-local/entrada/' + sistema)
    bruto = filho(base, 'manifesto.json').read_bytes()
    manifesto = json.loads(bruto.decode('utf-8-sig'))
    exigir(manifesto['versao'] == 1 and manifesto['sistema'] == sistema, 'manifesto incompatível')
    pasta = filho(raiz, 'roms/' + sistema)
    xml = filho(pasta, 'gamelist.xml')
    cat = Catalogo(xml.read_bytes())
    indice = {j['path']: j for j in cat.games}
    entradas = {i['entrada']:i for i in itens}
    exigir(set(entradas) == {v['entrada'] for v in manifesto['itens']}, 'entrada sem associação')
    formatos, pares, alvos, usados, resultado = [], [], {}, set(), []
    conteudos = {i['sha256']:i['destino'] for i in itens if i['acao']=='reutilizar'}
    for v in sorted(manifesto['itens'], key=lambda i:(i['jogo'],i['campo'],i['entrada'])):
        jogo, campo = indice[v['jogo']], v['campo']
        exigir(campo in {'image','thumbnail','marquee','fanart','mix','extra1'}, campo)
        exigir((jogo['path'], campo) not in usados, 'papel repetido')
        usados.add((jogo['path'], campo))
        exigir(filho(pasta,jogo['path']).is_file(), jogo['path'])
        item = entradas[v['entrada']]
        exigir(item['acao'] in ('novo','reutilizar','repetido-na-entrada'), item['acao'])
        src = filho(base, item['entrada'])
        h = item['sha256']
        exigir(src.suffix.lower() in {'.jpg','.jpeg','.png'} and digest(src) == h, src)
        if h not in conteudos:
            titulo = jogo.get('title') or jogo['name']
            nome = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '-', titulo).strip(' .')
            exigir(nome and len(nome) <= 180, 'título inválido para publicação')
            sub = item['entrada'].rsplit('/',1)[0]
            caminho = sub+'/'+nome+'-'+h[-12:].upper()+src.suffix.lower()
            alvo = filho(pasta,caminho)
            exigir(alvo.parent.is_dir() and not alvo.exists() and caminho.casefold() not in alvos, alvo)
            formatos.append((src,alvo,h))
            alvos[caminho.casefold()] = h
            conteudos[h] = caminho
        caminho = conteudos[h]
        if caminho.casefold() not in alvos:
            destino = filho(pasta,caminho)
            exigir(formato(destino) == destino.suffix.lower().replace('.jpeg','.jpg'), destino)
            pares.append((src,destino,h))
        exigir(campo not in jogo or jogo[campo] == caminho, 'papel já preenchido')
        if campo not in jogo:
            from xml.sax.saxutils import escape
            acrescentar(cat,jogo,[f'<{campo}>{escape(caminho)}</{campo}>'])
        resultado.append(dict(jogo=jogo['path'],campo=campo,caminho=caminho,sha256=h))
    novo = cat.resultado()
    textos = [(xml,cat.bruto,novo)] if novo != cat.bruto else []
    if aplicar:
        exigir(filho(base, 'manifesto.json').read_bytes()==bruto, 'manifesto alterado')
        transacao(raiz,textos,formatos,[],pares)
    return resultado, len(textos)+len(formatos)


def main():
    """Emite JSON por linha para uso antes de copiar mídias de um scraper."""
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--sistema', required=True)
    cli.add_argument('--manifesto', action='store_true')
    cli.add_argument('--aplicar', action='store_true')
    args = cli.parse_args()
    exigir(not args.aplicar or args.manifesto, 'aplicação requer manifesto')
    itens = list(comparar(Path(__file__).resolve().parents[1], args.sistema))
    if args.manifesto:
        saida, total = importar(Path(__file__).resolve().parents[1],args.sistema,itens,args.aplicar)
        print(json.dumps(dict(itens=saida,alteracoes=total),ensure_ascii=False))
        return 0
    for item in itens:
        print(json.dumps(item, ensure_ascii=False))
    return 3 if any(i['acao'] != 'novo' for i in itens) else 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as erro:
        sys.exit(f'Falha na entrada: {erro}')

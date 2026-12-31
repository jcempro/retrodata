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


def main():
    """Emite JSON por linha para uso antes de copiar mídias de um scraper."""
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--sistema', required=True)
    args = cli.parse_args()
    itens = list(comparar(Path(__file__).resolve().parents[1], args.sistema))
    for item in itens:
        print(json.dumps(item, ensure_ascii=False))
    return 3 if any(i['acao'] != 'novo' for i in itens) else 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as erro:
        sys.exit(f'Falha na entrada: {erro}')

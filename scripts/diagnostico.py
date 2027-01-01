# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia.
"""Recebe o relatório a partir do SHARE ou de cópia local."""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from arcade import salvar
from catalogo import filho

ROOT = Path(__file__).resolve().parents[1]
ORIGEM = r'\\BATOCERA\share\system\logs\retrodata\diagnostico.json'
PASTA = '.retrodata-local/batocera44'


def ler(p):
    if not p.is_file() or p.is_symlink():
        raise ValueError('arquivo indisponível')
    with p.open('rb') as f:
        b = f.read((1 << 20) + 1)
    if len(b) > 1 << 20:
        raise ValueError('arquivo muito grande')
    return b, validar(b)


def validar(b):
    if len(b) > 1 << 20:
        raise ValueError('arquivo muito grande')
    d = json.loads(b.decode('utf-8'))
    if d.get('esquema') != 1 or d.get('origem') != 'retrodata44':
        raise ValueError('formato desconhecido')
    for rel in [d['ultima']] + (
        [d['completa']] if d.get('completa') else []
    ):
        if (
            not re.fullmatch('[a-f0-9]{32}', rel['id'])
            or not re.fullmatch('[a-f0-9]{64}', rel['pacote'])
            or not re.fullmatch('[0-9T:+.-]{19,32}', rel['utc'])
            or type(rel['rapido']) is not bool
            or not rel['itens']
        ):
            raise ValueError('cabeçalho inválido')
        for i in rel['itens']:
            if i['estado'] not in (
                'FALHA',
                'OK',
                'PENDENTE',
            ) or not re.fullmatch('[a-z0-9_]{1,64}', i['codigo']):
                raise ValueError('item inválido')
    return d


def importar(origem, raiz=ROOT):
    return guardar(ler(origem)[0], raiz)


def guardar(b, raiz=ROOT):
    d = validar(b)
    destino = filho(raiz, PASTA + '/diagnostico.json')
    destino.parent.mkdir(parents=True, exist_ok=True)
    anterior = ler(destino)[0] if destino.exists() else None
    if anterior != b:
        if anterior:
            nome = hashlib.sha256(anterior).hexdigest() + '.json'
            copia = filho(raiz, PASTA + '/' + nome)
            if not copia.exists():
                salvar(copia, anterior, None)
            if ler(copia)[0] != anterior:
                raise ValueError('histórico divergente')
        salvar(destino, b, anterior)
    if ler(destino)[0] != b:
        raise ValueError('cópia divergente')
    return destino, d


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--origem', type=Path, default=Path(ORIGEM))
    args = cli.parse_args()
    try:
        caminho, d = importar(args.origem)
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        RecursionError,
    ) as e:
        print('Falha na leitura ou cópia.', type(e).__name__)
        print(
            (
                'Confira SHARE, permissões ou use '
                '--origem com a cópia JSON.'
            )
        )
        return 2
    print('Arquivo local', caminho)
    for r in (d['ultima'], d.get('completa')):
        if r:
            print('Rápida' if r['rapido'] else 'Completa', r['utc'])
            for i in r['itens']:
                if i['estado'] != 'OK':
                    print(i['estado'], i['codigo'])
    return 0


if __name__ == '__main__':
    sys.exit(main())

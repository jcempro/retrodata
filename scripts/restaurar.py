# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso sob licença, sem garantia.
"""Restauração assistida e conservadora de lotes locais do acervo."""
import argparse
import json
import os
import re
import sys
import uuid
from pathlib import Path

from acervo import gravar
from catalogo import exigir, filho
from midias import digest

RAIZ = Path(__file__).resolve().parents[1]


def colecao(rel):
    """Restringe a reversão às listas do EmulationStation e ao índice."""
    return re.fullmatch(
        r'system/configs/emulationstation/collections/'
        r'(?:custom-[a-z0-9]+(?:-[a-z0-9]+)*\.cfg|retrodata\.json)',
        rel,
    ) is not None


def preparar(raiz, identificador):
    """Rejeita lotes incompletos, destinos ocupados e alterações posteriores."""
    exigir(re.fullmatch('[a-f0-9]{32}', identificador), 'lote inválido')
    lote = filho(raiz, '.retrodata-local/' + identificador)
    exigir(filho(lote, 'concluido').is_file() and not filho(lote, 'restaurado').exists(),
           'lote incompleto ou já restaurado')
    plano = json.loads(filho(lote, 'plano.json').read_bytes())
    acoes, vistos = [], set()
    for op, rel, outro, h in plano:
        entrada = op == 'formato' and rel.startswith('.retrodata-local/entrada/')
        exigir(rel.startswith('roms/') or rel == 'config/fontes.json' or entrada
               or (op == 'texto' and colecao(rel)), rel)
        atual, anterior = filho(raiz, rel), filho(lote, rel)
        if op == 'texto':
            exigir(digest(atual) == h and digest(anterior) == outro, rel)
            exigir(rel.endswith(('.txt','.xml','.json','.csv','.sha256')) or colecao(rel), rel)
            src, dst = anterior, atual
        elif op in ('reserva', 'controle', 'formato'):
            exigir(outro.startswith('roms/') or (
                entrada and colecao(outro)
                and rel.startswith('.retrodata-local/entrada/colecoes-')
                and Path(rel).name == Path(outro).name), outro)
            par = filho(raiz, outro)
            if op == 'formato':
                exigir((entrada or digest(atual) == h) and digest(par) == h, rel)
                src, dst = par, filho(lote, 'extensoes/' + outro)
            else:
                exigir(digest(anterior) == h and par.is_file(), rel)
                if op == 'reserva':
                    exigir(digest(par) == h, outro)
                else:
                    exigir(rel.endswith('.sha256') and outro.endswith('.sha256'), rel)
                    exigir(not atual.with_suffix('').exists(), rel)
                src, dst = anterior, atual
            exigir(not dst.exists(), dst)
        else:
            raise ValueError(f'operação desconhecida {op}')
        exigir(src not in vistos and dst not in vistos, 'sobreposição no lote')
        vistos.update((src, dst))
        acoes.append((op, src, dst, outro, h))
    ordem = {'controle': 0, 'reserva': 0, 'texto': 1, 'formato': 2}
    return lote, sorted(acoes, key=lambda a: ordem[a[0]])


def restaurar(raiz, identificador, aplicar=False):
    """Restaura dependências antes dos textos e retém a versão revertida."""
    lote, acoes = preparar(raiz, identificador)
    if not aplicar:
        return len(acoes)
    lock = lote.parent / 'em-aplicacao'
    with lock.open('x') as arq:
        arq.write(str(os.getpid()))
    concluidas = []
    historico = lote / ('reversao-' + uuid.uuid4().hex)
    try:
        for op, src, dst, outro, h in acoes:
            if op == 'texto':
                exigir(digest(src) == outro and digest(dst) == h, dst)
                antigo, novo = src.read_bytes(), dst.read_bytes()
                copia = historico / dst.relative_to(raiz)
                copia.parent.mkdir(parents=True, exist_ok=True)
                copia.write_bytes(novo)
                exigir(digest(copia) == h, copia)
                gravar(dst, antigo, novo)
                concluidas.append((op, dst, antigo, novo))
                exigir(digest(dst) == outro, dst)
            else:
                exigir(digest(src) == h and not dst.exists(), dst)
                dst.parent.mkdir(parents=True, exist_ok=True)
                src.rename(dst)
                concluidas.append((op, dst, src, h))
                exigir(digest(dst) == h, dst)
        (lote / 'restaurado').touch(exist_ok=False)
    except BaseException:
        for op, dst, a, b in reversed(concluidas):
            if op == 'texto':
                gravar(dst, b, a)
            else:
                exigir(not a.exists() and digest(dst) == b, dst)
                dst.rename(a)
        raise
    lock.unlink()
    return len(acoes)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('lote')
    cli.add_argument('--aplicar', action='store_true')
    args = cli.parse_args()
    print('Operações', restaurar(RAIZ, args.lote, args.aplicar))

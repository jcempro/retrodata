# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso sob licença, sem garantia.
"""Confere a cadeia local do Windows sem executar o jogo ou carregar config.sh."""
import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

from acervo import transacao
from catalogo import Catalogo, exigir, filho
from midias import digest

RAIZ = Path(__file__).resolve().parents[1]
CHAMADA = re.compile(r'exec "\$dir/\.\./windows\.launcher\.sh" "\$dir" "([^"$' + chr(96) + r'\\]+\.exe)" "\$@"', re.I)


def resolver(raiz, relativo):
    """Confere segmentos com caixa Linux e recusa links, inclusive no Windows."""
    caminho = filho(raiz, relativo)
    atual = raiz
    for nome in caminho.relative_to(raiz).parts:
        exigir(nome in {p.name for p in atual.iterdir()}, f'grafia divergente {nome}')
        atual /= nome
    exigir(atual.is_file(), atual)
    return caminho


def ler_pc(pc):
    """Reconhece o modelo de encaminhamento local sem avaliar código Bash."""
    raw = pc.read_bytes()
    exigir(raw.startswith(b'#!/bin/bash\n') and b'\r' not in raw, pc)
    linhas = [l for l in raw.decode().splitlines() if l.strip() and not l.startswith('#')]
    exigir(len(linhas) == 3 and linhas[:2] == [
        'set -eu', 'dir="$(cd -- "$(dirname -- "$0")" && pwd -P)"'], pc)
    match = CHAMADA.fullmatch(linhas[-1])
    exigir(match, f'chamada não reconhecida {pc}')
    return resolver(pc.parent, match[1])


def arvore(pc, exe):
    """Monta cobertura mínima de lançamento. Nunca inclui o próprio manifesto."""
    dados = {pc.name: digest(pc)}
    cursor = dados
    for nome in exe.relative_to(pc.parent).parts[:-1]:
        cursor = cursor.setdefault(nome, {})
    cursor[exe.name] = digest(exe)
    return dados


def conferir_mapa(real, esperado):
    """Valida somente as folhas exigidas, sem apagar cobertura adicional."""
    for nome, valor in esperado.items():
        if not isinstance(real, dict) or nome not in real:
            return False
        if isinstance(valor, dict):
            if not conferir_mapa(real[nome], valor):
                return False
        elif not isinstance(real[nome], str) or real[nome].lower() != valor:
            return False
    return True


def sem_duplicatas(pares):
    """Uma chave repetida jamais autoriza a gravação de um manifesto."""
    exigir(len({k.casefold() for k, _ in pares}) == len(pares), 'chaves JSON em conflito')
    return dict(pares)


def auditar(raiz, iniciar=False, excluir=()):
    """Confere catálogo, encaminhadores e mapas. Só inicializa objetos vazios."""
    pasta = filho(raiz, 'roms/windows')
    launcher = resolver(pasta, 'windows.launcher.sh').read_bytes()
    exigir(launcher.startswith(b'#!/bin/bash\n') and b'\r' not in launcher, 'launcher LF')
    cat = Catalogo(resolver(pasta, 'gamelist.xml').read_bytes())
    linhas, textos, pares, pastas = [], [], [], set()
    for jogo in cat.games:
        if jogo['@id'] and jogo['@id'] in excluir:
            linhas.append((jogo['path'], '-', 'excluido-da-leitura'))
            continue
        pc = resolver(pasta, jogo['path'])
        exigir(pc.suffix == '.pc' and pc.parent.parent == pasta, pc)
        exe = ler_pc(pc)
        nome = pc.parent.name
        exigir(nome.casefold() not in pastas, 'prefixo compartilhado')
        pastas.add(nome.casefold())
        mapas = [filho(pasta, n) for n in (f'{nome}/{nome}.sha256.json', f'{nome}.sha256.json')]
        encontrados = [p for p in mapas if p.exists()]
        estado = 'ausente' if not encontrados else 'duas-autoridades'
        if len(encontrados) == 1:
            mapa = encontrados[0]
            antes = mapa.read_bytes()
            dados = json.loads(antes.decode('utf-8-sig'), object_pairs_hook=sem_duplicatas)
            exigir(isinstance(dados, dict), mapa)
            try:
                esperado = arvore(pc, exe)
            except OSError as erro:
                linhas.append((jogo['path'], '-', f'leitura-bloqueada-{erro.errno}'))
                continue
            estado = ('confere' if conferir_mapa(dados, esperado)
                      else 'divergente' if dados else 'vazio')
            if iniciar and estado == 'vazio':
                novo = json.dumps(esperado, ensure_ascii=False, indent=2) + '\n'
                textos.append((mapa, antes, novo.encode()))
                pares.extend([(pc, pc, esperado[pc.name]), (exe, exe, digest(exe))])
        linhas.append((jogo['path'], exe.relative_to(pasta).as_posix(), estado))
    if iniciar:
        exigir(all(x[2] in {'vazio','confere','excluido-da-leitura'} for x in linhas), 'mapas pendentes')
        transacao(raiz, textos, [], [], pares)
    return linhas


def main():
    """Exibe resultados antes da operação. Não aciona o frontend ou Wine."""
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--iniciar-vazios', action='store_true')
    cli.add_argument('--detalhes', action='store_true')
    cli.add_argument('--excluir-id', action='append', default=[],
                     help='não abrir arquivos de um ID local sob revisão')
    args = cli.parse_args()
    linhas = auditar(RAIZ, args.iniciar_vazios, args.excluir_id)
    if args.detalhes:
        for linha in linhas:
            print(*linha)
    print('Estado de entrada', Counter(x[2] for x in linhas))
    aceitos = {'confere','vazio'} if args.iniciar_vazios else {'confere'}
    return 3 if any(x[2] not in aceitos for x in linhas) else 0


if __name__ == '__main__':
    sys.exit(main())

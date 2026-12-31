# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso sob licença, sem garantia.
"""Reconcilia controles avulsos somente com uma cópia de jogo comprovada."""
import argparse
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from acervo import rastreados, transacao
from catalogo import Catalogo, filho
from midias import digest

RAIZ = Path(__file__).resolve().parents[1]


def planejar(raiz, protegidos):
    """Confronta controles antigos e atuais com o hash real do jogo no XML."""
    textos, pares, mover, eventos = [], [], [], []
    for xml in sorted(filho(raiz, 'roms').glob('*/gamelist.xml')):
        pasta = filho(raiz, xml.parent.relative_to(raiz).as_posix())
        cat = Catalogo(filho(pasta, xml.name).read_bytes())
        nomes = {j['path'] for j in cat.games}
        ativos, antigos = defaultdict(list), []
        for f in sorted(pasta.glob('*.sha256')):
            arq = filho(pasta, f.name)
            jogo = filho(pasta, f.stem)
            bruto = arq.read_bytes()
            m = re.fullmatch(r'([0-9a-fA-F]{64})  ([^\r\n]+)\r?\n?', bruto.decode('utf-8-sig'))
            if not m:
                eventos.append(('invalido', f.name))
                continue
            h = m[1].lower()
            if not jogo.exists():
                antigos.append((arq, h))
            elif './' + jogo.name in nomes and jogo.is_file():
                ativos[h].append((jogo, arq))
                if m[2] != jogo.name:
                    if digest(jogo) != h or arq in protegidos:
                        eventos.append(('revisar-nome', arq.name))
                        continue
                    textos.append((arq, bruto, bruto.replace(b'  ' + m[2].encode(), b'  ' + jogo.name.encode(), 1)))
                    pares.append((jogo, jogo, h))
                    eventos.append(('corrigir-nome', arq.name))
        for arq, h in antigos:
            if arq in protegidos or len(ativos[h]) != 1 or './'+arq.stem in nomes:
                eventos.append(('revisar', arq.name))
                continue
            jogo, controle = ativos[h][0]
            if digest(jogo) != h:
                eventos.append(('divergente', arq.name))
                continue
            pares.extend([(jogo, jogo, h), (controle, controle, digest(controle))])
            mover.append((arq, controle, digest(arq)))
            eventos.append(('reservar', arq.name, controle.name))
    return eventos, textos, pares, mover


def main():
    """Simula por padrão. Apenas controles comprovados podem ir para reserva."""
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--aplicar', action='store_true')
    cli.add_argument('--detalhes', action='store_true')
    args = cli.parse_args()
    eventos, textos, pares, mover = planejar(RAIZ, rastreados(RAIZ))
    print(Counter(e[0] for e in eventos))
    if args.detalhes:
        for e in eventos:
            print(*e)
    if args.aplicar:
        transacao(RAIZ, textos, [], [], pares, mover)
    return 3 if any(e[0] not in ('reservar','corrigir-nome') for e in eventos) else 0


if __name__ == '__main__':
    sys.exit(main())

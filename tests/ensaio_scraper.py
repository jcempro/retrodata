# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia.
"""Integração com capas reais e ROMs simuladas."""

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import coleta  # noqa: E402
import restaurar  # noqa: E402
from catalogo import Catalogo, exigir, filho  # noqa: E402
from midias import digest  # noqa: E402


def main():
    s = 'n64'
    original = filho(ROOT, 'roms/n64/gamelist.xml').read_bytes()
    cfg = coleta.configurar(ROOT)
    cfg['limite'] = 50
    with tempfile.TemporaryDirectory(
        dir=filho(ROOT, '.retrodata-local')
    ) as t:
        raiz = Path(t)
        local = raiz / '.retrodata-local'
        local.mkdir()
        pasta = raiz / 'roms/n64'
        (pasta / 'media/image').mkdir(parents=True)
        xml = pasta / 'gamelist.xml'
        xml.write_bytes(original)
        for j in Catalogo(original).games:
            filho(pasta, j['path']).write_bytes(b'fixture')
        exigir(
            coleta.executar(raiz, cfg, [s], True, False) == 0,
            'coleta',
        )
        rel = json.loads((local / 'scraper-n64.json').read_bytes())
        exigir(rel['plano'], 'sem amostras')
        atual = xml.read_bytes()
        campos = {
            j['path']: j['thumbnail']
            for j in Catalogo(atual).games
            if 'thumbnail' in j
        }
        for a in rel['plano']:
            p = filho(pasta, campos[a['jogo']])
            h = digest(p)
            exigir(
                h == a['sha256']
                and p.stem.endswith('-' + h[-12:].upper()),
                'conteúdo',
            )
            exigir(
                Path(str(p) + '.sha256').read_text()
                == f'{h.upper()}  {p.name}\n',
                'controle',
            )
        hashes = [digest(p) for p in pasta.rglob('*.png')]
        exigir(len(set(hashes)) == len(hashes), 'repetição física')
        exigir(not list((local / 'entrada/n64').iterdir()), 'resíduo')
        with tempfile.TemporaryDirectory(
            dir=local / 'entrada/n64'
        ) as area:
            _, qtd = coleta.processar(
                raiz, s, cfg, Path(area), atual, [], True
            )
            exigir(
                qtd == 0 and xml.read_bytes() == atual, 'repetição'
            )
        lotes = list(local.glob('*/concluido'))
        exigir(len(lotes) == 1, 'lotes extras')
        restaurar.restaurar(raiz, lotes[0].parent.name, True)
        exigir(
            xml.read_bytes() == original
            and not list(pasta.rglob('*.png*')),
            'reversão',
        )
        print(
            'OK',
            len(campos),
            'associações',
            len(hashes),
            'arquivos únicos. Reversão integral.',
        )


if __name__ == '__main__':
    main()

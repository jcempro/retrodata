# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso sob licença, sem garantia.
"""Fila JSONL offline. A escolha de enviar cada dúvida ao LocalWorker é externa."""
import json
from pathlib import Path

from catalogo import Catalogo, datas, filho, fontes

RAIZ = Path(__file__).resolve().parents[1]


def pendencias(raiz):
    """Expõe apenas chave pública, título, região e motivo. Nenhuma descrição ou caminho."""
    indice = fontes(filho(raiz, 'config/fontes.json'))
    for xml in sorted(filho(raiz,'roms').glob('*/gamelist.xml')):
        sistema = xml.parent.name
        cat = Catalogo(filho(raiz,xml.relative_to(raiz).as_posix()).read_bytes())
        eventos = []
        datas(cat, sistema, indice, eventos)
        por_caminho = {j['path']:j for j in cat.games}
        for evento in eventos:
            if evento[0] != 'revisar-data':
                continue
            j = por_caminho[evento[1]]
            yield dict(sistema=sistema, id=j['@id'], titulo=j['name'],
                       regiao=j.get('region'), motivo=evento[0])


if __name__ == '__main__':
    for item in pendencias(RAIZ):
        print(json.dumps(item,ensure_ascii=False))

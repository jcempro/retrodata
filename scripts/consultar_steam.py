# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso sob licença, sem garantia.
"""Aquisição opcional de datas da Steam por AppID previamente associado."""
import datetime as dt
import json
import re
import sys
from pathlib import Path
from urllib.request import HTTPRedirectHandler, build_opener

from catalogo import exigir, fontes

MESES = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()


class SemRedirecao(HTTPRedirectHandler):
    """Limita cada leitura ao endereço fixo do serviço público."""

    def redirect_request(self, *args):
        """Recusa sair do endpoint permitido."""
        return None


def data_steam(resposta, appid):
    """Extrai data inglesa completa, sem assumir mês, ano ou lançamento futuro."""
    item = resposta[appid]
    exigir(item['success'] is True, 'AppID indisponível')
    dado = item['data']['release_date']
    exigir(dado['coming_soon'] is False, 'lançamento futuro')
    partes = dado['date'].replace(',', '').split()
    exigir(len(partes) == 3, 'data Steam incompleta')
    a, b, ano = partes
    mes, dia = (a, b) if a in MESES else (b, a)
    exigir(mes in MESES and dia.isdecimal() and len(ano) == 4, 'formato Steam desconhecido')
    return dt.date(int(ano), MESES.index(mes) + 1, int(dia)).isoformat()


def consultar(url):
    """Envia somente o AppID público. Não envia nomes ou caminhos locais."""
    match = re.fullmatch(r'https://store\.steampowered\.com/app/([1-9][0-9]*)/', url)
    exigir(match, 'origem sem AppID Steam válido')
    appid = match[1]
    endpoint = ('https://store.steampowered.com/api/appdetails?appids=' + appid
                + '&filters=release_date&l=english&cc=us')
    with build_opener(SemRedirecao).open(endpoint, timeout=15) as resposta:
        bruto = resposta.read(65537)
        exigir(resposta.status == 200 and len(bruto) <= 65536, 'resposta Steam inválida')
    return data_steam(json.loads(bruto), appid)


def conferir(caminho):
    """Retorna evidências em JSON. Divergência exige revisão antes de importar."""
    for item in fontes(caminho).values():
        if not item['origem'].startswith('https://store.steampowered.com/'):
            continue
        data = consultar(item['origem'])
        print(json.dumps({'origem': item['origem'], 'data': data}, ensure_ascii=False))
        exigir(data == item['data'], 'divergência entre fonte e registro local')


if __name__ == '__main__':
    try:
        conferir(Path(__file__).resolve().parents[1] / 'config/fontes.json')
    except Exception as erro:
        sys.exit(f'Consulta inconclusiva, sem alteração local: {erro}')

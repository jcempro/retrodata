# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso sob licença, sem garantia.
"""Consulta opcional de fatos públicos por título explícito e identificador."""
import json
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from catalogo import exigir


def buscar(base, **params):
    """Limita respostas públicas e identifica o cliente. Sem credenciais."""
    url = base + '?' + urlencode(params)
    req = Request(url, headers={'User-Agent':'retrodata/1.0 (https://github.com/jcempro/retrodata)'})
    with urlopen(req, timeout=40) as resposta:
        bruto = resposta.read(12000001)
        exigir(len(bruto) <= 12000000, 'resposta excessiva')
    return json.loads(bruto)


def entidades(titulos, idioma='en'):
    """Resolve títulos exatos de artigos, sem pesquisar por similaridade."""
    base = 'https://www.wikidata.org/w/api.php'
    itens = buscar(base, action='wbgetentities', sites=idioma+'wiki',
                   titles='|'.join(titulos), props='info|claims|sitelinks|labels',
                   languages='en', sitefilter=idioma+'wiki', format='json')
    exigir('entities' in itens, str(itens.get('error')))
    for k, item in itens['entities'].items():
        if 'missing' in item:
            continue
        yield k, item


def valores(snaks):
    """Extrai só declarações explícitas de data ou entidade."""
    for snak in snaks:
        if snak.get('rank') == 'deprecated':
            continue
        valor = snak.get('mainsnak', snak).get('datavalue', {}).get('value')
        if isinstance(valor, dict):
            yield valor.get('id', valor)


def fatos(qid, item, idioma='en'):
    """Retorna apenas fatos de publicação e qualificadores, sem texto livre."""
    claims = item['claims']
    datas = []
    for c in claims.get('P577', []):
        qual = c.get('qualifiers', {})
        for d in valores([c]):
            datas.append(dict(data=d['time'][1:11], precisao=d['precision'],
                              plataformas=list(valores(qual.get('P400', []))),
                              regioes=list(valores(qual.get('P291', []))),
                              calendario=d.get('calendarmodel','').split('/')[-1]))
    return dict(qid=qid, artigo=item['sitelinks'][idioma+'wiki']['title'],
                titulo=item['labels'].get('en',{}).get('value',''),
                revisao=item['lastrevid'], plataformas=list(valores(claims.get('P400', []))),
                datas=datas)


def filtrar(ficha, plataforma, regiao):
    """Exige um dia gregoriano único qualificado para a edição e a região."""
    import datetime
    exigir(plataforma in ficha['plataformas'], 'plataforma ausente')
    datas = {d['data'] for d in ficha['datas'] if d['precisao'] == 11
             and d['calendario'] == 'Q1985727'
             and d['plataformas'] == [plataforma] and d['regioes'] == [regiao]}
    exigir(len(datas) == 1, f'data ausente ou ambígua em {ficha["qid"]}')
    return datetime.date.fromisoformat(datas.pop()).isoformat()


def consultar_wikidata(item):
    """Resolve um QID autorizado e revalida o lançamento sem enviar dados locais."""
    import re
    m = re.fullmatch(r'https://www\.wikidata\.org/wiki/(Q[1-9][0-9]*)', item['origem'])
    exigir(m, 'identificador Wikidata inválido')
    qid = m[1]
    idioma = item['wiki']
    resposta = buscar('https://www.wikidata.org/w/api.php', action='wbgetentities',
                      ids=qid, props='info|claims|sitelinks|labels', languages='en',
                      sitefilter=idioma+'wiki', format='json')
    ficha = fatos(qid, resposta['entities'][qid], idioma)
    exigir(ficha['artigo'] == item['artigo'], 'identidade do artigo mudou')
    data = filtrar(ficha, item['plataforma'], item['pais'])
    return data, ficha['revisao']

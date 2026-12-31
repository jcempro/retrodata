# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso sob licença, sem garantia.
"""Auditoria do conjunto FBNeo do Batocera 44, sem extrair ou trocar ROMs."""
import argparse
import hashlib
import json
import re
import subprocess
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET

from catalogo import Catalogo, exigir, filho
from midias import assinatura

RAIZ = Path(__file__).resolve().parents[1]
REV = 'a251c76229f1637e433b93e29845039752771b6d'
SHA = '66518d687aba86d4bbe69da1fb89e63493ead30a694cf9b9f4cffa15637dbba1'
URL = (f'https://raw.githubusercontent.com/libretro/FBNeo/{REV}/dats/'
       'FinalBurn%20Neo%20%28ClrMame%20Pro%20XML%2C%20Arcade%20only%29.dat')


def obter_dat(raiz, baixar):
    """Verifica a cópia local ou fixa o DAT público pela revisão e SHA-256."""
    caminho = filho(raiz, '.retrodata-local/FBNeo-44.dat')
    if baixar and not caminho.exists():
        from urllib.request import urlopen
        with urlopen(URL, timeout=60) as resposta:
            dados = resposta.read(16000000)
        exigir(hashlib.sha256(dados).hexdigest() == SHA, 'DAT recebido divergente')
        caminho.parent.mkdir(exist_ok=True)
        with caminho.open('xb') as saida:
            saida.write(dados)
    dados = caminho.read_bytes()
    exigir(hashlib.sha256(dados).hexdigest() == SHA, 'DAT local divergente')
    return ET.fromstring(dados)


def chave(itens):
    """A multiplicidade faz parte do conjunto. CRC sozinho não identifica ROM."""
    return tuple(sorted((t, h) for _, t, h in itens))


def indexar(dat):
    """Indexa conjuntos completos e componentes próprios dos pacotes split."""
    jogos, indice = {}, defaultdict(list)
    for g in dat.findall('game'):
        nome = g.attrib['name']
        exigir(nome not in jogos, nome)
        itens, proprios = [], []
        for rom in g.findall('rom'):
            a = rom.attrib
            if a.get('status') == 'nodump' or not a.get('crc'):
                continue
            item = a['name'], int(a['size']), a['crc'].lower()
            itens.append(item)
            if 'merge' not in a:
                proprios.append(item)
        jogos[nome] = g
        for modo, membros in [('completo', itens), ('split', proprios)]:
            if membros and (modo != 'split' or len(membros) < len(itens)):
                indice[chave(membros)].append((nome, modo, sorted(membros)))
    return jogos, indice


def sete(p, *opcoes):
    """Usa a instalação do 7-Zip sem shell, prompt, curingas ou extração em disco."""
    exe = Path('C:/Program Files/7-Zip/7z.exe')
    exigir(exe.is_file(), '7-Zip ausente')
    proc = subprocess.run([str(exe), *opcoes, '-sccUTF-8', '-spd', '--', str(p)],
                          stdin=subprocess.DEVNULL, capture_output=True, timeout=180)
    exigir(proc.returncode == 0, f'erro 7z {proc.returncode} em {p.name}')
    return proc.stdout.decode('utf-8-sig')


def listar7(p):
    """Exige membros simples, não cifrados e com tamanho e CRC explícitos."""
    texto = sete(p, 'l', '-slt', '-ba')
    membros = []
    for bloco in re.split(r'\r?\n\r?\n', texto.strip()):
        campos = dict(l.split(' = ', 1) for l in bloco.splitlines() if ' = ' in l)
        nome = campos['Path']
        if campos.get('Attributes','').startswith('D'):
            continue
        partes = nome.replace('\\', '/').split('/')
        exigir(not any(x in ('', '.', '..') for x in partes) and ':' not in nome and
               campos.get('Encrypted') == '-' and re.fullmatch('[0-9A-Fa-f]{8}', campos['CRC']), nome)
        membros.append(('/'.join(partes), int(campos['Size']), campos['CRC'].lower()))
    return membros


def examinar(p, testar):
    """Distingue cabeçalho real, diretório de membros e teste integral dos bytes."""
    with p.open('rb') as entrada:
        cab = entrada.read(6)
    if cab.startswith(b'PK\x03\x04'):
        with zipfile.ZipFile(p) as z:
            itens = [(m.filename, m.file_size, f'{m.CRC:08x}') for m in z.infolist()
                     if not m.is_dir()]
            exigir(0 < sum(t for _, t, _ in itens) <= 1024**3, 'tamanho ZIP fora do limite')
            if testar:
                exigir(z.testzip() is None, 'CRC inválido')
        return 'zip', itens
    if cab == b'7z\xbc\xaf\x27\x1c':
        itens = listar7(p)
        exigir(0 < sum(t for _, t, _ in itens) <= 1024**3, 'tamanho 7z fora do limite')
        if testar:
            sete(p, 't')
        return '7z', itens
    return cab[:3].decode('ascii', 'replace'), []


def identificar(itens, jogos, indice):
    """Resolve somente assinatura integral unívoca e separa divergências nominais."""
    opcoes = indice.get(chave(itens), [])
    exatos = [op for op in opcoes if op[2] == sorted(itens)]
    if len(exatos or opcoes) != 1:
        return dict(estado='ambiguo' if opcoes else 'sem-correspondencia',
                    candidatos=sorted({op[0] for op in opcoes}))
    nome, modo, _ = (exatos or opcoes)[0]
    g = jogos[nome]
    return dict(estado='exato' if exatos else 'nomes-internos', conjunto=nome,
                modo=modo, pai=g.get('cloneof'), dependencia=g.get('romof'),
                ano=g.findtext('year'), titulo=g.findtext('description'))


def auditar(raiz, dat, testar):
    """Produz uma linha por jogo e registra pendências sem alterar os pacotes."""
    jogos, indice = indexar(dat)
    pasta = filho(raiz, 'roms/fbneo')
    cat = Catalogo(filho(pasta, 'gamelist.xml').read_bytes())
    for jogo in cat.games:
        p = filho(pasta, jogo['path'])
        try:
            antes = assinatura(p)
            tipo, itens = examinar(p, testar)
            exigir(antes == assinatura(p), 'arquivo mudou')
            info = identificar(itens, jogos, indice) if itens else {'estado':'formato'}
            if 'conjunto' in info:
                info['nome_correto'] = p.name == info['conjunto'] + '.' + tipo
            yield dict(arquivo=jogo['path'], formato=tipo, crc_testado=bool(itens and testar), **info)
        except (OSError, ValueError, RuntimeError, KeyError, zipfile.BadZipFile,
                subprocess.TimeoutExpired) as erro:
            yield dict(arquivo=jogo['path'], estado='erro', motivo=str(erro))


def cruzar(dados):
    """Separa identidade, nome de carga e presença local de pais e BIOS."""
    validos = defaultdict(list)
    for item in dados:
        if item['estado'] == 'exato' and item.get('crc_testado'):
            validos[item['conjunto']].append(item)
    for item in dados:
        if 'conjunto' not in item:
            continue
        item['nome_sugerido'] = item['conjunto'] + '.' + item['formato']
        item['conflito'] = len(validos[item['conjunto']]) > 1
        # Presença por hash não garante que o núcleo alcance o nome de carga.
        item['relacoes'] = {}
        for nome in {item['pai'], item['dependencia']} - {None}:
            presentes = validos.get(nome, [])
            if len(presentes) == 1:
                estado = 'nome-local' if presentes[0]['nome_correto'] else 'nome-divergente'
            else:
                estado = 'ambiguo' if presentes else 'nao-confirmado-no-catalogo'
            item['relacoes'][nome] = estado
    return dados


def main():
    """Emite JSONL offline ou resumo. O código 3 mantém a revisão aberta."""
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--baixar', action='store_true')
    cli.add_argument('--testar', action='store_true')
    cli.add_argument('--jsonl', action='store_true')
    args = cli.parse_args()
    dados = list(auditar(RAIZ, obter_dat(RAIZ, args.baixar), args.testar))
    cruzar(dados)
    if args.jsonl:
        for item in dados:
            print(json.dumps(item, ensure_ascii=False))
    else:
        print(Counter(d['estado'] for d in dados))
        print('Nomes divergentes', sum(d.get('nome_correto') is False for d in dados))
    return 3 if any(d['estado'] != 'exato' or not d.get('nome_correto')
                    or d.get('relacoes') or d.get('conflito') or not d.get('crc_testado') for d in dados) else 0


if __name__ == '__main__':
    sys.exit(main())

# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso sob licença, sem garantia.
"""Verifica e prepara uma cópia isolada de CCD/IMG/SUB sem publicar o jogo."""
import argparse
import json
import subprocess
import uuid
import zlib
from pathlib import Path

from arcade import listar7, sete
from catalogo import Catalogo, exigir, filho
from midias import digest

RAIZ = Path(__file__).resolve().parents[1]


def validar(itens):
    """Admite uma única imagem CloneCD sem subpastas e com setores coerentes."""
    exigir(len(itens) == 3 and len({Path(n).stem for n, _, _ in itens}) == 1, 'conjunto ambíguo')
    tamanhos = {Path(n).suffix: t for n, t, _ in itens}
    exigir(set(tamanhos)=={'.ccd','.img','.sub'} and
           all('/' not in n and '\\' not in n and not n.startswith('-') for n, _, _ in itens),
           'membros inesperados')
    setores, sobra = divmod(tamanhos['.img'],2352)
    exigir(0 < setores <= 450000 and not sobra and tamanhos['.sub'] == setores*96
           and 0 < tamanhos['.ccd'] <= 1024**2, 'tamanhos incompatíveis')
    return setores


def conferir(destino, itens):
    """Confere assinaturas internas, tamanhos, CRC e hashes do material preparado."""
    hashes = {}
    for n, t, crc in itens:
        p = filho(destino,n)
        exigir(p.stat().st_size==t, p)
        soma = 0
        with p.open('rb') as stream:
            for bloco in iter(lambda:stream.read(1024**2),b''):
                soma = zlib.crc32(bloco,soma)
        exigir(f'{soma:08x}'==crc,p)
        if n.endswith('.ccd'):
            exigir(p.read_bytes().startswith(b'[CloneCD]'), 'descritor CCD incompatível')
        hashes[n] = digest(p)
    return hashes


def preparar(raiz, origem, gravar=False):
    """Usa o hash da origem como chave de repetição. Nunca extrai em roms."""
    antes = digest(origem)
    itens = listar7(origem)
    setores = validar(itens)
    destino = filho(raiz,'.retrodata-local/psx/'+antes)
    if destino.exists():
        exigir(conferir(destino,itens)==json.loads(filho(destino,'hashes.json').read_bytes()),
               'preparação divergente')
        return 'já conferido', destino
    sete(origem,'t')
    if not gravar:
        return f'íntegro, {setores} setores', origem
    tmp = destino.with_name('parcial-'+uuid.uuid4().hex)
    tmp.mkdir(parents=True)
    # Cada fluxo vai para um nome validado e aberto exclusivamente pelo script.
    for n, t, _ in itens:
        with filho(tmp,n).open('xb') as saida:
            subprocess.run(['C:/Program Files/7-Zip/7z.exe','x','-so','-spd','--',str(origem),n],
                           stdin=subprocess.DEVNULL,stdout=saida,timeout=180,check=True)
    hashes = conferir(tmp,itens)
    exigir(digest(origem)==antes and not destino.exists(), 'origem ou destino alterado')
    (tmp/'hashes.json').write_text(json.dumps(hashes,indent=2),encoding='utf-8')
    tmp.rename(destino)
    return 'preparado', destino


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--preparar',action='store_true')
    args = cli.parse_args()
    pasta = filho(RAIZ,'roms/psx')
    for jogo in Catalogo(filho(pasta,'gamelist.xml').read_bytes()).games:
        if jogo['path'].lower().endswith('.7z'):
            print(*preparar(RAIZ,filho(pasta,jogo['path']),args.preparar))

# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso sob licença, sem garantia.
"""Conferência local para Batocera 44, sem carregar ROMs ou executar jogos."""
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

from catalogo import Catalogo, exigir, filho

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'system/configs/emulationstation'))
from retrodata_windows import conferir_pc


def conferir_bios(raiz):
    """Compara as variantes aceitas pelo verificador oficial, sem redistribuí-las."""
    perfil = json.loads(filho(raiz, 'config/bios-44.json').read_text('utf-8'))
    exigir(perfil['versao'] == 44, 'perfil inválido')
    for sistema, arquivos in perfil['sistemas'].items():
        for nome, aceitos in arquivos.items():
            p = filho(raiz, nome)
            if not p.is_file() or p.name not in {f.name for f in p.parent.iterdir()}:
                yield sistema, nome, 'ausente ou caixa divergente'
                continue
            with p.open('rb') as arq:
                valor = hashlib.file_digest(arq, lambda: hashlib.md5(usedforsecurity=False)).hexdigest()
            yield sistema, nome, 'confere' if valor in aceitos else 'divergente'


def verificar_jogos(pasta):
    """Confere destino e detecta os conflitos conhecidos de formato e lançamento."""
    cat = Catalogo(filho(pasta, 'gamelist.xml').read_bytes())
    for jogo in cat.games:
        nome = jogo['path']
        p = filho(pasta, nome)
        if not p.exists():
            yield nome, 'ausente'
        elif pasta.name == 'fbneo':
            with p.open('rb') as stream:
                magic = stream.read(4)
            if p.suffix.lower() == '.zip' and magic != b'PK\x03\x04':
                yield nome, 'ZIP divergente ' + magic.hex()
            if re.search(r'\[\d+\]', p.stem):
                yield nome, 'validar nome pelo DAT do núcleo'
        elif pasta.name == 'psx' and p.suffix.lower() == '.7z':
            yield nome, 'verificar suporte 7z'
        elif pasta.name == 'windows' and p.is_file() and p.suffix.lower() == '.pc':
            try:
                conferir_pc(pasta, p)
            except (ValueError, OSError) as erro:
                yield nome, str(erro)


def main():
    """Lê as plataformas efetivas. Código 3 indica pendências da inspeção."""
    problemas = 0
    for sistema, nome, status in conferir_bios(ROOT):
        print(sistema, nome, status)
        problemas += status != 'confere'
    for p in sorted((ROOT / 'roms').glob('*/gamelist.xml')):
        pasta = filho(ROOT, p.parent.relative_to(ROOT).as_posix())
        contagem = Counter()
        for nome, motivo in verificar_jogos(pasta):
            contagem[motivo] += 1
            if '--detalhes' in sys.argv:
                print(pasta.name, motivo, nome)
        print(pasta.name, dict(contagem))
        problemas += contagem.total()
    return 3 if problemas else 0


if __name__ == '__main__':
    sys.exit(main())

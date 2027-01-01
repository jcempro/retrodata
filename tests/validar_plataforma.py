# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia.
"""Executa unittest sem omissões e compara casos entre plataformas."""

import argparse
import hashlib
import io
import json
import os
import platform
import sys
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from arcade import publicar  # noqa: E402
from catalogo import filho  # noqa: E402


def ambiente(local):
    if sys.platform.startswith('linux'):
        home = filho(local, 'home-linux')
        home.mkdir(exist_ok=True)
        os.environ.update(HOME=str(home), TMPDIR=str(home))
        pwsh = filho(local, 'pwsh-linux/pwsh')
        if pwsh.is_file():
            os.environ['PATH'] = (
                str(pwsh.parent) + os.pathsep + os.environ['PATH']
            )
    os.environ.update(
        POWERSHELL_TELEMETRY_OPTOUT='1',
        POWERSHELL_UPDATECHECK='Off',
        DOTNET_CLI_TELEMETRY_OPTOUT='1',
    )


def assinatura():
    """Inclui as entradas de teste e a implementação sob avaliação."""
    h = hashlib.sha256()
    for padrao in (
        'tests/*.py',
        'scripts/*.py',
        'scripts/*.ps1',
        'scripts/*.cmd',
        'roms/*.ps1',
        'roms/windows/*.sh',
        'roms/windows/*/*.pc',
        'system/batocera.conf',
        'system/configs/emulationstation/*.py',
        'system/configs/emulationstation/*.cfg',
        'system/configs/emulationstation/*.json',
        'system/configs/emulationstation/collections/*.cfg',
        'system/configs/emulationstation/collections/*.json',
        'config/*.*',
        'shaders/configs/*/*.yml',
        'roms/*/gamelist.xml',
    ):
        for p in sorted(
            ROOT.glob(padrao), key=lambda x: x.as_posix()
        ):
            h.update(p.relative_to(ROOT).as_posix().encode() + b'\0')
            h.update(hashlib.sha256(p.read_bytes()).digest())
    return h.hexdigest()


class Registro(unittest.TextTestResult):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.iniciados = []
        self.aprovados = []

    def startTest(self, test):
        self.iniciados.append(test.id())
        super().startTest(test)

    def addSuccess(self, test):
        self.aprovados.append(test.id())
        super().addSuccess(test)


def comparar(a, b):
    erros = []
    if a['sistema'] == b['sistema']:
        erros.append('mesma plataforma')
    if a['assinatura'] != b['assinatura']:
        erros.append('fontes ou configurações diferentes')
    for r in (a, b):
        if (
            not r['sucesso']
            or not r['casos']
            or r['casos'] != r['aprovados']
            or len(set(r['casos'])) != len(r['casos'])
        ):
            erros.append('execução incompleta em ' + r['sistema'])
    if a['casos'] != b['casos']:
        erros.extend(
            sorted(set(a['casos']) ^ set(b['casos']))
            or ['casos divergentes']
        )
    return erros


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        '--comparar',
        action='store_true',
        help='confere os dois relatórios já produzidos',
    )
    args = cli.parse_args()
    local = filho(ROOT, '.retrodata-local')
    local.mkdir(exist_ok=True)
    win = filho(local, 'testes-windows.json')
    linux = filho(local, 'testes-linux.json')
    if args.comparar:
        a, b = (json.loads(p.read_bytes()) for p in (win, linux))
        erros = comparar(a, b)
        if a['assinatura'] != assinatura():
            erros.append('relatórios desatualizados')
        if erros:
            print(*erros, sep='\n')
            return 1
        print(
            'Paridade confirmada',
            len(a['casos']),
            'casos nos dois sistemas.',
        )
        return 0
    ambiente(local)
    inicio = time.monotonic()
    antes = assinatura()
    suite = unittest.defaultTestLoader.discover(str(ROOT / 'tests'))
    esperados = suite.countTestCases()
    runner = unittest.TextTestRunner(
        stream=sys.stderr, resultclass=Registro
    )
    with redirect_stdout(io.StringIO()):
        r = runner.run(suite)
    casos = sorted(r.iniciados)
    ok = (
        r.wasSuccessful()
        and esperados > 0
        and not r.skipped
        and len(set(casos)) == len(casos) == esperados
        and casos == sorted(r.aprovados)
        and assinatura() == antes
    )
    rel = dict(
        sistema=platform.system(),
        kernel=platform.release(),
        python=platform.python_version(),
        assinatura=antes,
        casos=casos,
        aprovados=sorted(r.aprovados),
        ignorados=[t.id() for t, _ in r.skipped],
        erros=[t.id() for t, _ in r.errors + r.failures],
        segundos=round(time.monotonic() - inicio, 2),
        sucesso=ok,
    )
    out = win if os.name == 'nt' else linux
    publicar(out, rel)
    print(
        out,
        len(r.aprovados),
        'aprovados de',
        esperados,
        'sucesso',
        ok,
    )
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())

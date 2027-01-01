# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia.
"""Instala e executa o coletor privado com Python 3.11 a 3.14."""

import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.request
import venv
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
from automatizar import trava  # noqa: E402
from catalogo import exigir, filho  # noqa: E402
from midias import digest  # noqa: E402

ROOT = BASE.parent
DEPS = ('Scrapy==2.20.0', 'Pillow==13.0.0', 'py7zr==1.1.5')
PIP = 'pip-26.0.1-py3-none-any.whl'
URL = (
    'https://files.pythonhosted.org/packages/de/f0/'
    'c81e05b613866b76d2d1066490adf1a3dbc4ee9d9c839961c3fc8a6997af/'
    + PIP
)
SHA = (
    'bdb1b08f4274833d62c1aa29e20907365a2ceb950410df15fc9521bad440122b'
)
TESTE = (
    'import scrapy,PIL,py7zr;from PIL import Image;'
    "assert py7zr.__version__=='1.1.5';"
    'from scrapy.crawler import CrawlerProcess;'
    'from scrapy.utils.reactor import install_reactor;'
    "assert (scrapy.__version__,PIL.__version__)==('2.20.0','13.0.0')"
)
PIP_MAIN = (
    'import sys,runpy;sys.path.insert(0,sys.argv.pop(1));'
    "runpy.run_module('pip',run_name='__main__')"
)


def rodar(args, tempo=60):
    return subprocess.run(
        [str(a) for a in args],
        stdin=subprocess.DEVNULL,
        timeout=tempo,
        check=True,
    )


def ambiente_privado(py):
    if not py.is_file():
        return False
    try:
        subprocess.run(
            [
                str(py),
                '-I',
                '-B',
                '-c',
                'import ssl,sys,pathlib;'
                'assert sys.prefix != sys.base_prefix;'
                'assert pathlib.Path(sys.prefix).resolve() == '
                'pathlib.Path(sys.argv[1]).resolve()',
                str(py.parent.parent),
            ],
            check=True,
            capture_output=True,
            timeout=30,
        )
        return True
    except (OSError, subprocess.SubprocessError):
        return False


def verificar(py):
    if not ambiente_privado(py):
        return False
    try:
        for args in (
            ['-c', TESTE],
            ['-m', 'pip', '--isolated', 'check'],
        ):
            subprocess.run(
                [str(py), '-I', '-B', *args],
                capture_output=True,
                check=True,
                timeout=60,
            )
        return True
    except (OSError, subprocess.SubprocessError):
        return False


def wheel(p):
    """Usa pip verificado inclusive em Ubuntu sem ensurepip."""
    from arcade import salvar

    anterior = p.read_bytes() if p.exists() else None
    if (
        anterior is not None
        and hashlib.sha256(anterior).hexdigest() == SHA
    ):
        return p
    with urllib.request.urlopen(URL, timeout=45) as f:
        b = f.read(4 << 20)
    exigir(hashlib.sha256(b).hexdigest() == SHA, 'pip divergente')
    salvar(p, b, anterior)
    return p


def preparar(raiz):
    exigir(
        (3, 11) <= sys.version_info[:2] <= (3, 14),
        'Python 3.11 a 3.14',
    )
    local = filho(raiz, '.retrodata-local')
    local.mkdir(exist_ok=True)
    win = os.name == 'nt'
    pasta = filho(
        local,
        'scrapy-env'
        if win
        else 'scrapy-linux-' + sys.implementation.cache_tag,
    )
    py = pasta / ('Scripts/python.exe' if win else 'bin/python')
    exigir(
        not py.is_symlink()
        and py.resolve().is_relative_to(pasta.resolve()),
        'executável externo',
    )
    if verificar(py):
        return py
    with trava(raiz):
        if verificar(py):
            return py
        print('Preparando Scrapy e Pillow em', pasta, flush=True)
        if not ambiente_privado(py):
            if not win:
                # exFAT não suporta o link lib64 criado por venv.
                filho(pasta, 'lib64').mkdir(
                    parents=True, exist_ok=True
                )
            venv.EnvBuilder(with_pip=False, symlinks=False).create(
                pasta
            )
        exigir(
            py.resolve().is_relative_to(pasta.resolve())
            and ambiente_privado(py),
            'Python externo',
        )
        cache = filho(
            local,
            'wheels-'
            + sys.platform
            + '-'
            + sys.implementation.cache_tag,
        )
        cache.mkdir(exist_ok=True)
        cmd = [
            py,
            '-I',
            '-B',
            '-c',
            PIP_MAIN,
            wheel(filho(local, PIP)),
            '--isolated',
            '--disable-pip-version-check',
            '--no-cache-dir',
            '--quiet',
        ]
        req = ['--only-binary=:all:', *DEPS, 'pip==26.0.1']
        instalar = [
            *cmd,
            'install',
            '--no-index',
            '--find-links',
            cache,
            '--no-compile',
            *req,
        ]
        if any(cache.glob('scrapy-*.whl')) and any(
            cache.glob('py7zr-*.whl')
        ):
            try:
                rodar(instalar, 1200)
                if verificar(py):
                    return py
            except subprocess.SubprocessError:
                pass
        rodar(
            [
                *cmd,
                'download',
                '--index-url',
                'https://pypi.org/simple',
                '--dest',
                cache,
                *req,
            ],
            1200,
        )
        rodar(instalar, 1200)
        if not verificar(py):
            rodar([*instalar, '--force-reinstall'], 1200)
        exigir(
            verificar(py),
            'ambiente incompleto, confira o acesso ao PyPI',
        )
    return py


def gatilho(raiz, sistemas):
    p = filho(raiz, 'config/scraper.json')
    dados = p.read_bytes()
    cfg = json.loads(dados)
    intervalo = cfg['intervalo']
    exigir(
        type(intervalo) is int and 60 <= intervalo <= 86400,
        'intervalo inválido',
    )
    marca = [hashlib.sha256(dados).hexdigest()]
    for s in sorted(sistemas or cfg['sistemas']):
        exigir(
            s in ('nes', 'snes', 'n64', 'megadrive', 'psx', 'ps2'),
            'sistema não autorizado',
        )
        xml = filho(raiz, 'roms/' + s + '/gamelist.xml')
        marca.append((s, digest(xml) if xml.exists() else None))
    return marca, intervalo


def observar(raiz, cmd):
    """Aguarda o catálogo estabilizar e isola os ciclos Scrapy."""
    import argparse

    cli = argparse.ArgumentParser()
    cli.add_argument('--sistema', action='append')
    cli.add_argument('--aplicar', action='store_true', required=True)
    cli.add_argument('--observar', action='store_true')
    args = cli.parse_args()
    anterior = None
    print(
        'Observando catálogos e configuração. Ctrl+C encerra.',
        flush=True,
    )
    while True:
        intervalo = 90
        try:
            marca, intervalo = gatilho(raiz, args.sistema)
            if marca != anterior:
                time.sleep(5)
                if gatilho(raiz, args.sistema)[0] == marca:
                    if subprocess.call(cmd) == 0:
                        anterior = marca
                    else:
                        print(
                            'Falha, nova tentativa no próximo ciclo.',
                            flush=True,
                        )
        except (OSError, ValueError, KeyError, TypeError) as erro:
            print('Evento adiado', erro, flush=True)
        time.sleep(intervalo)


def menu(raiz):
    import restaurar

    print('Retrodata | Capas, nomes e coleções')
    print('1  Simular sem mudar a biblioteca')
    print('2  Aplicar uma vez e guardar backup')
    print('3  Observar e aplicar enquanto a janela estiver aberta')
    print('4  Desfazer um lote de imagens, catálogo ou coleções')
    print('5  Validar instalação')
    print('6  Simular coleções de todos os sistemas')
    print('7  Aplicar coleções de todos os sistemas com backup')
    print('8  Informar acesso ScreenScraper para esta sessão')
    print('0  Sair')
    escolha = input('Opção [1] ').strip() or '1'
    if escolha == '8':
        import screenscraper

        screenscraper.informar()
        print('Escolha agora a operação de coleta.')
        escolha = (
            input('1 simular, 2 aplicar, 3 observar [1] ').strip()
            or '1'
        )
        exigir(escolha in ('1', '2', '3'), 'opção inválida')
    if escolha == '0':
        return None
    if escolha in ('6', '7'):
        import colecoes

        print(
            'Conferindo catálogos e conteúdo de arcade...', flush=True
        )
        colecoes.executar(raiz, escolha == '7')
        return None
    if escolha == '4':
        lote = input(
            'Cole o código de 32 caracteres do backup '
        ).strip()
        with trava(raiz):
            _, acoes = restaurar.preparar(raiz, lote)
            print(len(acoes), 'operações de restauração')
            if (
                input('Para desfazer, escreva RESTAURAR ').strip()
                == 'RESTAURAR'
            ):
                print(
                    'Operações restauradas',
                    restaurar.restaurar(raiz, lote, True),
                )
        return None
    if escolha == '5':
        return ['--preparar']
    exigir(escolha in ('1', '2', '3'), 'opção inválida')
    op = json.loads(filho(raiz, 'config/scraper.json').read_bytes())
    sistemas = op['sistemas']
    print('0  Todos os sistemas configurados')
    for i, s in enumerate(sistemas, 1):
        print(i, ' ', s)
    v = input('Sistema [0] ').strip() or '0'
    exigir(
        v.isdecimal() and 0 <= int(v) <= len(sistemas),
        'sistema inválido',
    )
    args = [] if int(v) == 0 else ['--sistema', sistemas[int(v) - 1]]
    if escolha in ('2', '3'):
        args.append('--aplicar')
    if escolha == '3':
        args.append('--observar')
    return args


def main():
    py = preparar(ROOT)
    if sys.argv[1:] == ['--menu']:
        selecao = menu(ROOT)
        if selecao is None:
            return 0
        sys.argv[1:] = selecao
    if sys.argv[1:] == ['--preparar']:
        print('Ambiente validado', py, *DEPS)
        return 0
    cmd = [
        str(py),
        '-I',
        '-B',
        '-X',
        'utf8',
        str(BASE / 'coleta.py'),
        *(a for a in sys.argv[1:] if a != '--observar'),
    ]
    if '--observar' in sys.argv:
        return observar(ROOT, cmd)
    return subprocess.call(cmd)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print('Scraper encerrado.')
    except (
        OSError,
        ValueError,
        RuntimeError,
        subprocess.SubprocessError,
    ) as erro:
        sys.exit('Instalação ou execução interrompida. ' + str(erro))

# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso sob licença, sem
# garantia.
"""Despacha .pc do retrodata pelo emulador sh do batocera-launch
44.
"""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

PASTA = Path('/userdata/roms/windows')
BLOQUEADO = 'Phantom Breaker Battle Grounds Ultimate (BR)'
CHAMADA = re.compile(
    r'exec "\$dir/\.\./windows\.launcher\.sh" '
    r'"\$dir" "([^"$\x60\\\r\n]+\.exe)" "\$@"'
)
INICIO = [
    '#!/bin/bash',
    'set -eu',
    'dir="$(cd -- "$(dirname -- "$0")" && pwd -P)"',
]


def exigir(condicao, motivo):
    """Impede execução parcial e informa o erro ao frontend."""
    if not condicao:
        raise ValueError(motivo)


def caminho_local(pasta, caminho):
    """Restringe a seleção a um caminho real do sistema, sem links
    internos.
    """
    exigir(
        caminho.is_absolute() and '..' not in caminho.parts,
        'caminho inválido',
    )
    relativo = caminho.relative_to(pasta)
    exigir(
        relativo.parts
        and relativo.parts[0].casefold() != BLOQUEADO.casefold(),
        'entrada suspensa para análise de segurança',
    )
    atual = pasta
    for parte in relativo.parts:
        atual /= parte
        exigir(not atual.is_symlink(), 'link interno recusado')
    exigir(atual.exists(), 'caminho ausente')
    return relativo


def conferir_pc(pasta, pc, catalogo=None):
    """Só permite o modelo Bash local catalogado, sem interpretar
    o JSON ou o EXE.
    """
    relativo = caminho_local(pasta, pc)
    exigir(
        len(relativo.parts) == 2
        and pc.suffix == '.pc'
        and pc.is_file(),
        'estrutura .pc inválida',
    )
    raiz = (
        catalogo
        if catalogo is not None
        else ler_xml(pasta / 'gamelist.xml')
    )
    jogos = [
        j
        for j in raiz.findall('game')
        if j.findtext('path') == './' + relativo.as_posix()
    ]
    exigir(
        raiz.tag == 'gameList' and len(jogos) == 1,
        'entrada ausente ou ambígua',
    )
    exigir(
        jogos[0].get('id') != '81459',
        'entrada suspensa para análise de segurança',
    )
    exigir(pc.stat().st_size <= 16384, 'encaminhador grande demais')
    dados = pc.read_bytes()
    exigir(
        b'\r' not in dados and b'\0' not in dados, 'o .pc exige LF'
    )
    # Apenas comentários de linha inteira são livres. O restante é
    # sintaxe fixa.
    linhas = dados.decode('utf-8').split('\n')
    corpo = [linhas[0]] + [
        linha
        for linha in linhas[1:]
        if linha and not linha.startswith('#')
    ]
    exigir(
        len(corpo) == 4 and corpo[:3] == INICIO,
        'encaminhador fora do contrato',
    )
    chamada = CHAMADA.fullmatch(corpo[3])
    exigir(chamada is not None, 'chamada Bash inesperada')
    nome = chamada[1]
    exigir(
        not nome.startswith('/')
        and all(p not in ('', '.', '..') for p in nome.split('/')),
        'EXE fora da pasta do jogo',
    )
    exe = pc.parent / nome
    caminho_local(pasta, exe)
    exigir(exe.is_file(), 'destino não é um arquivo')
    launcher = pasta / 'windows.launcher.sh'
    caminho_local(pasta, launcher)
    exigir(
        launcher.is_file() and os.access(launcher, os.X_OK),
        'launcher sem permissão de execução',
    )
    return exe


def comando(pasta, rom, argumentos):
    """Preserva a linha de comando nativa e só especializa os .pc
    regulares.
    """
    relativo = caminho_local(pasta, rom)
    exigir(
        argumentos.count('-system') == 1 and '-rom' not in argumentos,
        'parâmetros do sistema inválidos',
    )
    i = argumentos.index('-system')
    exigir(
        argumentos[i + 1 : i + 2] == ['windows'], 'sistema inválido'
    )
    cmd = ['batocera-launch', '-rom', str(rom)]
    if rom.suffix.lower() == '.pc' and rom.is_file():
        conferir_pc(pasta, rom)
        # O frontend também pode anexar -emulator/-core ao forçar uma
        # escolha.
        # Preservamos os argumentos de controle e substituímos só
        # esses pares.
        restantes = iter(argumentos)
        for arg in restantes:
            if arg in ('-emulator', '-core'):
                valor = next(restantes, '')
                exigir(
                    valor and not valor.startswith('-'),
                    'opção do emulador incompleta',
                )
            else:
                cmd.append(arg)
        return cmd + ['-emulator', 'sh', '-core', 'sh']
    if rom.suffix.lower() == '.exe' and len(relativo.parts) > 1:
        exigir(
            not any((pasta / relativo.parts[0]).glob('*.pc')),
            'executável interno. Selecione a entrada .pc do jogo',
        )
    exigir(
        rom.suffix.lower()
        in {'.pc', '.wine', '.wsquashfs', '.wtgz', '.exe'},
        'extensão desconhecida',
    )
    return cmd + argumentos


def verificar_acervo(pasta, equipamento=False):
    """Compartilha a verificação estrutural do catálogo entre host
    e destino.
    """
    registros = []
    catalogo = ler_xml(pasta / 'gamelist.xml')
    for jogo in catalogo.findall('game'):
        nome = jogo.findtext('path', '')
        if not nome.endswith('.pc'):
            continue
        try:
            pc = pasta / nome
            caminho_local(pasta, pc)
            if pc.is_dir():
                continue
            conferir_pc(pasta, pc, catalogo)
            if equipamento:
                resultado = subprocess.run(
                    [
                        '/bin/bash',
                        str(pasta / 'windows.launcher.sh'),
                        '--verificar',
                        str(pc.parent),
                    ],
                    capture_output=True,
                    text=True,
                    timeout=10,
                )
                exigir(resultado.returncode == 0, 'Wine indisponível')
                registros.append(
                    (nome, 'OK', resultado.stdout.strip())
                )
            else:
                registros.append((nome, 'OK', 'estrutura'))
        except (
            ValueError,
            OSError,
            ET.ParseError,
            subprocess.TimeoutExpired,
        ) as erro:
            registros.append((nome, 'PENDENTE', str(erro)))
    exigir(registros, 'nenhum arquivo .pc local')
    return registros


def ler_xml(caminho, limite=16 * 1024 * 1024):
    """Lê XML local limitado sem aceitar DTD, arquivos especiais
    ou links.
    """
    exigir(
        not caminho.is_symlink() and caminho.is_file(),
        f'arquivo ausente ou inseguro: {caminho.name}',
    )
    exigir(
        caminho.stat().st_size <= limite,
        f'XML grande demais: {caminho.name}',
    )
    bruto = caminho.read_bytes()
    exigir(
        b'<!DOCTYPE' not in bruto.upper() and b'\0' not in bruto,
        'DTD ou codificação não permitida',
    )
    return ET.fromstring(bruto)


def conferir_frontend(raiz):
    """Confere o comando efetivo e as sobreposições que afetam
    Windows.
    """
    base = raiz / 'userdata/system/configs/emulationstation'
    cfg = raiz / 'usr/share/emulationstation/es_systems.cfg'
    afetados = []
    imagens = 0
    for f in [
        cfg,
        base / 'es_systems.cfg',
        *sorted(base.glob('es_systems_*.cfg')),
    ]:
        if f != cfg and not f.exists():
            continue
        doc = ler_xml(f)
        exigir(doc.tag == 'systemList', f'raiz incorreta em {f.name}')
        for sistema in doc.findall('system'):
            if sistema.findtext('name') != 'windows':
                continue
            if f == cfg:
                imagens += 1
            if f == cfg or sistema.find('extension') is not None:
                exigir(
                    '.pc'
                    in sistema.findtext('extension', '').split(),
                    'Windows sem extensão .pc',
                )
            if sistema.find('path') is not None:
                exigir(
                    sistema.findtext('path').rstrip('/')
                    == '/userdata/roms/windows',
                    'pasta Windows incompatível com o perfil',
                )
            if f != cfg:
                afetados.extend(
                    (f.name, c.text or '')
                    for c in sistema.findall('command')
                )
    exigir(
        imagens == 1,
        'Windows ausente ou duplicado na imagem instalada',
    )
    exigir(
        (base / 'retrodata_windows.py').is_file()
        and not (base / 'es_systems.cfg').exists()
        and len(afetados) == 1
        and afetados[0][0] == 'es_systems_retrodata.cfg'
        and afetados[0][1].split()
        == [
            '/usr/bin/python3',
            '-I',
            '-B',
            '/userdata/system/configs/emulationstation/'
            'retrodata_windows.py',
            '%ROM%',
            '%CONTROLLERSCONFIG%',
            '-system',
            '%SYSTEM%',
            '-gameinfoxml',
            '%GAMEINFOXML%',
            '-systemname',
            '%SYSTEMNAME%',
        ],
        'conflito de configuração do frontend',
    )
    return afetados[0][0]


def instalacao(raiz):
    """Enumera sondagens independentes para o diagnóstico breve e
    a homologação.
    """
    from importlib.metadata import entry_points

    def versao():
        """Recusa outra versão antes de declarar compatibilidade."""
        arquivo = raiz / 'usr/share/batocera/batocera.version'
        exigir(
            arquivo.is_file() and arquivo.stat().st_size < 4096,
            'Batocera 44 não confirmado',
        )
        texto = arquivo.read_text().strip()
        exigir(
            re.match(r'^44(?:\D|$)', texto),
            'Batocera 44 não confirmado',
        )
        return texto.splitlines()[0]

    def nativo():
        """Localiza o executável oficial sem iniciá-lo."""
        caminho = shutil.which('batocera-launch')
        exigir(caminho, 'batocera-launch indisponível')
        return caminho

    def plugin():
        """Lê metadados da instalação sem carregar o plugin."""
        exigir(
            any(
                p.name == 'sh'
                for p in entry_points(
                    group='batocera_launch.emulators'
                )
            ),
            'emulador sh indisponível',
        )
        return 'sh'

    def bash():
        """Verifica a presença do interpretador usado pelo
        emulador sh.
        """
        bash = raiz / 'bin/bash'
        exigir(
            bash.is_file() and os.access(bash, os.X_OK),
            'Bash ausente ou sem execução',
        )
        return '/bin/bash'

    yield 'versao', versao
    yield 'frontend', lambda: conferir_frontend(raiz)
    yield 'batocera-launch', nativo
    yield 'bash', bash
    yield 'emulador', plugin


def verificar(raiz=Path('/')):
    """Mantém a saída breve do comando --verificar."""
    for _, conferir in instalacao(raiz):
        conferir()
    registros = verificar_acervo(PASTA, equipamento=True)
    for nome, estado, detalhe in registros:
        print(estado, nome, detalhe)
    return 3 if any(r[1] != 'OK' for r in registros) else 0


def main():
    """Substitui o processo pelo launcher oficial ou falha sem
    iniciar o jogo.
    """
    if sys.argv[1:] == ['--verificar']:
        return verificar()
    exigir(len(sys.argv) >= 2, 'ROM ausente')
    cmd = comando(PASTA, Path(sys.argv[1]), sys.argv[2:])
    if cmd[-4:] == ['-emulator', 'sh', '-core', 'sh']:
        os.environ['RETRODATA_ORIGEM'] = 'es-windows-sh'
    os.execvp(cmd[0], cmd)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (ValueError, OSError, ET.ParseError) as erro:
        print(f'retrodata Windows: {erro}', file=sys.stderr)
        sys.exit(1)

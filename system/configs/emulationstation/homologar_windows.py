# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso sob licença, sem
# garantia.
"""Homologação técnica offline do Windows no Batocera 44. Não
inicia jogos.
"""

import argparse
import hashlib
import importlib.util
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree as ET

# As versões auditadas são fixadas para que --verificar nunca chame um
# launcher antigo que interprete a opção de diagnóstico como nome de
# pasta.
PONTE = (
    'bf5bff929f2decfe0b5ea9247542b132c66143d8b982ec90fc96d9b0ad9a8c7c'
)
LAUNCHER = (
    'd7ae9f989fb3744c7ba1ec8fdf3056526ddb014d34502724786c7f568721541b'
)
FALHAS = (
    OSError,
    ValueError,
    ET.ParseError,
    subprocess.SubprocessError,
    ImportError,
    RuntimeError,
    LookupError,
)
ACOES = {
    'ponte': (
        'Sincronize retrodata_windows.py e este diagnóstico '
        'da mesma revisão.'
    ),
    'versao': 'Confirme a imagem do Batocera 44 no aparelho.',
    'frontend': (
        'Confira o comando do sistema windows e os '
        'es_systems_*.cfg concorrentes.'
    ),
    'batocera-launch': (
        'Verifique a instalação do launcher oficial e o PATH.'
    ),
    'bash': 'Verifique /bin/bash e a permissão de execução.',
    'emulador': (
        'Confirme o plugin sh da instalação do batocera- launch.'
    ),
    'launcher': (
        'Verifique a revisão, o LF e a montagem executável '
        'de windows.launcher.sh.'
    ),
    'catalogo': (
        'Confira gamelist.xml, a raiz gameList e os caminhos .pc.'
    ),
    'estrutura': (
        'Confira o vínculo no catálogo, grafia, pasta, '
        'argumentos e destino do .pc.'
    ),
    'integridade': (
        'Compare os dois arquivos com a origem confiável '
        'antes de rever o mapa.'
    ),
    'python': (
        'Confira o interpretador /usr/bin/python3 usado '
        'pelo frontend.'
    ),
    'opcionais': (
        'Revise os arquivos opcionais e suas permissões sem '
        'ativá-los.'
    ),
    'wine': (
        'Confira o runner selecionado, sua instalação e a '
        'permissão de execução.'
    ),
    'prefixo': (
        'Confira montagem, espaço, permissões e system.reg '
        'sem apagar o prefixo.'
    ),
    'historico': (
        'Confira a última sessão no menu, o launch.log e o '
        'estado do prefixo.'
    ),
    'suspensao': (
        'Mantenha a suspensão até esclarecer a procedência '
        'e o alerta de segurança.'
    ),
    'inventario': (
        'Concilie arquivos .pc em disco com entradas únicas '
        'do catálogo.'
    ),
}


def exigir(condicao, detalhe):
    """Interrompe somente a verificação afetada."""
    if not condicao:
        raise ValueError(detalhe)


def registrar(itens, codigo, estado, detalhe):
    """Adiciona diagnóstico estruturado e uma orientação de
    correção.
    """
    item = dict(
        codigo=codigo, estado=estado, detalhe=str(detalhe)[:400]
    )
    if estado not in ('OK', 'NATIVO'):
        item['acao'] = ACOES[codigo]
    itens.append(item)


def testar(itens, codigo, funcao):
    """Isola falhas para que o restante do relatório continue
    disponível.
    """
    try:
        resultado = funcao()
    except FALHAS as erro:
        mensagem = (
            'tempo limite excedido'
            if isinstance(erro, subprocess.TimeoutExpired)
            else str(erro)
        )
        registrar(itens, codigo, 'FALHA', mensagem)
        return None
    registrar(
        itens,
        codigo,
        'OK',
        resultado if isinstance(resultado, str) else 'conferido',
    )
    return resultado


def seguro(base, caminho):
    """Impede leitura ou gravação através de links internos e
    travessia.
    """
    atual = base
    for parte in caminho.relative_to(base).parts:
        exigir(parte not in ('', '..', '.'), 'caminho inválido')
        atual /= parte
        exigir(not atual.is_symlink(), f'link recusado em {parte}')
    return caminho


def ler(p, limite):
    """Restringe a leitura de metadados a arquivos regulares de
    tamanho limitado.
    """
    exigir(
        not p.is_symlink()
        and p.is_file()
        and p.stat().st_size <= limite,
        f'arquivo ausente, especial ou excessivo: {p.name}',
    )
    return p.read_bytes()


def ponte_local(raiz):
    """Carrega apenas o despachante distribuído em conjunto com
    este script.
    """
    arq = seguro(
        raiz,
        raiz / 'userdata/system/configs/emulationstation/'
        'retrodata_windows.py',
    )
    bruto = ler(arq, 128 * 1024).replace(b'\r\n', b'\n')
    exigir(
        hashlib.sha256(bruto).hexdigest() == PONTE,
        'versão do despachante divergente',
    )
    spec = importlib.util.spec_from_file_location(
        'retrodata_windows', arq
    )
    modulo = importlib.util.module_from_spec(spec)
    # Não reler o arquivo nem aceitar bytecode em cache após a
    # conferência.
    exec(compile(bruto, str(arq), 'exec'), vars(modulo))
    return modulo


def shell(raiz, dados, pasta=None):
    """Testa sintaxe ou resolve o runner com os bytes já
    verificados, em ambiente limpo.
    """
    args = [str(raiz / 'bin/bash'), '--noprofile', '--norc']
    if pasta is None:
        args += ['-n']
    else:
        args += ['-s', '--', '--verificar', str(pasta)]
    # Não herdar BASH_ENV, funções exportadas, RUNNER ou opções de
    # instalação.
    proc = subprocess.run(
        args,
        input=dados,
        capture_output=True,
        timeout=10,
        env={
            'PATH': '/usr/bin:/bin:/usr/sbin:/sbin',
            'HOME': '/userdata/system',
            'LC_ALL': 'C',
        },
    )
    exigir(
        proc.returncode == 0,
        'Bash inválido' if pasta is None else 'Wine indisponível',
    )
    if pasta is None:
        return 'sintaxe válida'
    nome = proc.stdout.decode().strip()
    exigir(
        nome and '\n' not in nome, 'resposta inesperada do launcher'
    )
    executavel = shutil.which(
        nome, path='/usr/bin:/bin:/usr/sbin:/sbin'
    )
    exigir(executavel, 'runner não executável')
    return executavel


def verificar_launcher(raiz, pasta):
    """Valida o script compartilhado antes de qualquer consulta a
    ele.
    """
    arquivo = seguro(raiz, pasta / 'windows.launcher.sh')
    dados = ler(arquivo, 128 * 1024)
    exigir(
        hashlib.sha256(dados).hexdigest() == LAUNCHER,
        'SHA-256 do launcher divergente',
    )
    exigir(os.access(arquivo, os.X_OK), 'sem permissão de execução')
    shell(raiz, dados)
    return dados


def sem_duplicatas(pares):
    """Uma chave repetida ou com caixa ambígua invalida o
    manifesto.
    """
    exigir(
        len({k.casefold() for k, _ in pares}) == len(pares),
        'chaves JSON em conflito',
    )
    return dict(pares)


def integridade(pc, exe):
    """Exige uma autoridade, compara os hashes do encaminhador e
    do destino.
    """
    pasta = pc.parent
    locais = [
        pasta / (pasta.name + '.sha256.json'),
        pasta.with_name(pasta.name + '.sha256.json'),
    ]
    mapas = [p for p in locais if p.exists() or p.is_symlink()]
    exigir(
        len(mapas) == 1,
        'mapa ausente' if not mapas else 'dois mapas de integridade',
    )
    dados = json.loads(
        ler(mapas[0], 16 * 1024 * 1024).decode('utf-8-sig'),
        object_pairs_hook=sem_duplicatas,
    )
    for arquivo in (pc, exe):
        folha = dados
        for parte in arquivo.relative_to(pasta).parts:
            exigir(
                isinstance(folha, dict) and parte in folha,
                f'folha ausente: {parte}',
            )
            folha = folha[parte]
        exigir(
            isinstance(folha, str)
            and re.fullmatch('[a-fA-F0-9]{64}', folha),
            f'hash inválido: {arquivo.name}',
        )
        antes = arquivo.stat()
        exigir(
            antes.st_nlink <= 1 and antes.st_size > 0,
            'arquivo vazio ou link físico',
        )
        with arquivo.open('rb') as entrada:
            h = hashlib.file_digest(entrada, 'sha256').hexdigest()
        depois = arquivo.stat()
        exigir(
            (antes.st_size, antes.st_mtime_ns, antes.st_ino)
            == (depois.st_size, depois.st_mtime_ns, depois.st_ino),
            'arquivo alterado durante a leitura',
        )
        exigir(
            h == folha.lower(), f'SHA-256 divergente: {arquivo.name}'
        )
    return 'SHA-256 do .pc e do EXE confirmado'


def prefixo(raiz, pasta):
    """Inspeciona estrutura e permissões sem criar arquivos de
    teste.
    """
    destino = seguro(
        raiz, raiz / 'userdata/saves/windows' / pasta.name
    )
    existente = destino
    while not existente.exists() and existente != raiz:
        existente = existente.parent
    for diretorio in (pasta, existente):
        exigir(
            diretorio.is_dir()
            and os.access(diretorio, os.W_OK | os.X_OK),
            f'sem acesso para gravação: {diretorio.name}',
        )
        exigir(
            shutil.disk_usage(diretorio).free > 0, 'volume sem espaço'
        )
    log = seguro(pasta, pasta / 'launch.log')
    exigir(
        not log.exists()
        or (log.is_file() and os.access(log, os.W_OK)),
        'log não gravável',
    )
    if not destino.exists():
        return 'primeiro uso, sem prefixo'
    reg = seguro(destino, destino / 'system.reg')
    exigir(
        reg.is_file() and reg.stat().st_size > 0,
        'prefixo existente sem system.reg válido',
    )
    return 'prefixo e system.reg presentes'


def opcionais(raiz, pasta):
    """Informa presença e ausência sem ler código, importar
    registros ou instalar.
    """
    prefixo = seguro(
        raiz, raiz / 'userdata/saves/windows' / pasta.name
    )
    cache = seguro(
        raiz, raiz / 'userdata/system/winecache/winetricks'
    )
    ferramenta = raiz / 'usr/wine/winetricks'
    winetricks = shutil.which('winetricks') or (
        ferramenta.is_file() and os.access(ferramenta, os.X_OK)
    )
    arquivos = [
        p
        for p in pasta.iterdir()
        if re.fullmatch(r'install.*\.reg', p.name, re.I)
    ]
    for p in arquivos:
        exigir(seguro(pasta, p).is_file(), 'registro inválido')
    config = seguro(pasta, pasta / 'config.sh')
    deps = seguro(prefixo, prefixo / '.deps.hash')
    exigir(
        not config.exists() or config.is_file(), 'config.sh inválido'
    )
    exigir(
        not deps.exists() or (deps.is_file() and deps.stat().st_size),
        'cache de dependências inválido',
    )
    flags = {
        'config.sh': config.is_file(),
        'Winetricks': winetricks,
        'cache': cache.is_dir(),
        '.deps.hash': deps.is_file(),
    }
    return (
        ', '.join(
            k + (' presente' if v else ' ausente')
            for k, v in flags.items()
        )
        + f', {len(arquivos)} registro(s) opcional(is)'
    )


def historico(raiz, pasta):
    """Usa apenas a última sessão e marcadores conhecidos, sem
    copiar logs privados.
    """
    log = seguro(pasta, pasta / 'launch.log')
    estado = seguro(
        raiz, raiz / 'userdata/saves/windows' / pasta.name / '.state'
    )
    if not log.exists():
        return 'PENDENTE', 'sem registro de sessão pelo menu'
    exigir(log.is_file(), 'log inválido')
    with log.open('rb') as arq:
        arq.seek(max(0, log.stat().st_size - 128 * 1024))
        sessao = (
            arq.read()
            .decode('utf8', 'replace')
            .rpartition('==== START ')
        )
    if not sessao[1] or not sessao[2].startswith(
        pasta.name + ' ===='
    ):
        return 'PENDENTE', 'início da última sessão não identificado'
    trecho = '\n'.join(
        re.findall(
            r'^\[\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\] (.*)$',
            sessao[2],
            re.M,
        )
    )
    tentativas = [
        nome
        for nome in (
            'tentativa 1',
            'fallback DXVK OFF',
            'fallback software',
        )
        if '[RUN] ' + nome in trecho
    ]
    if '[ERRO]' in trecho:
        return (
            'FALHA',
            'erro no último lançamento, tentativas: '
            + ', '.join(tentativas),
        )
    if (
        '[ROTA] EmulationStation -> batocera-launch -> sh -> .pc'
        not in trecho
    ):
        return (
            'PENDENTE',
            'última sessão sem confirmação da rota pelo menu',
        )
    if (
        not tentativas
        or '[WINE]' not in trecho
        or not estado.is_file()
        or trecho.rfind('[FAIL]') > trecho.rfind('[RUN]')
    ):
        return 'PENDENTE', 'última sessão incompleta'
    if estado.stat().st_mtime_ns < log.stat().st_mtime_ns:
        return 'PENDENTE', 'estado anterior ao log'
    valor = ler(estado, 1024).strip()
    if valor == b'status=fail':
        return 'FALHA', 'último lançamento falhou'
    if valor != b'status=ok' or '[DEPS] não aplicado' in trecho:
        return (
            'PENDENTE',
            'estado inconclusivo ou dependências pendentes',
        )
    return 'OK', 'última sessão registrada, ' + ', '.join(tentativas)


def avaliar(jogo, raiz, pasta, ponte, catalogo, launcher, repetidas):
    """Bloqueia IDs suspensos antes de sondar o caminho ou ler o
    executável.
    """
    nome = jogo.findtext('path', '')
    ficha = dict(id=jogo.get('id', ''), caminho=nome, testes=[])
    itens = ficha['testes']
    if (
        jogo.get('id') == '81459'
        or ponte.BLOQUEADO.casefold() in nome.casefold().split('/')
    ):
        registrar(
            itens,
            'suspensao',
            'BLOQUEADO',
            'leitura e execução suspensas',
        )
        return ficha
    try:
        exigir(
            len(jogo.findall('path')) == 1
            and nome.startswith('./')
            and '\\' not in nome
            and '..' not in nome.split('/'),
            'caminho não canônico',
        )
        pc = seguro(pasta, pasta / nome)
        if pc.is_dir():
            registrar(
                itens,
                'estrutura',
                'NATIVO',
                'diretório .pc fora da rota Bash',
            )
            return ficha
        exigir(
            pc.parent.name.casefold() not in repetidas,
            'mais de um .pc no mesmo prefixo',
        )
        exe = ponte.conferir_pc(pasta, pc, catalogo)
        ficha['executavel'] = exe.relative_to(pc.parent).as_posix()
        registrar(
            itens,
            'estrutura',
            'OK',
            'encaminhador e destino presentes',
        )
    except FALHAS as erro:
        registrar(itens, 'estrutura', 'FALHA', erro)
        return ficha

    testar(itens, 'integridade', lambda: integridade(pc, exe))
    testar(itens, 'prefixo', lambda: prefixo(raiz, pc.parent))
    testar(itens, 'opcionais', lambda: opcionais(raiz, pc.parent))
    if launcher:
        testar(
            itens, 'wine', lambda: shell(raiz, launcher, pc.parent)
        )
    else:
        registrar(
            itens,
            'wine',
            'PENDENTE',
            'resolução omitida sem launcher validado',
        )
    try:
        estado, detalhe = historico(raiz, pc.parent)
        registrar(itens, 'historico', estado, detalhe)
    except FALHAS as erro:
        registrar(itens, 'historico', 'FALHA', erro)
    return ficha


def inventariar(raiz, ponte, launcher, relatorio):
    """Confere entradas locais, compartilhamento de prefixo e
    arquivos sem ficha.
    """
    sistema = relatorio['sistema']
    pasta = seguro(raiz, raiz / 'userdata/roms/windows')
    catalogo = ponte.ler_xml(pasta / 'gamelist.xml')
    exigir(catalogo.tag == 'gameList', 'raiz de catálogo inválida')
    jogos = [
        j
        for j in catalogo.findall('game')
        if j.findtext('path', '').lower().endswith('.pc')
    ]
    exigir(jogos, 'nenhum .pc catalogado')
    nomes = {j.findtext('path') for j in jogos}
    pastas = Counter(
        Path(j.findtext('path')).parent.name.casefold() for j in jogos
    )
    repetidas = {k for k, n in pastas.items() if n > 1}
    for jogo in jogos:
        ficha = avaliar(
            jogo, raiz, pasta, ponte, catalogo, launcher, repetidas
        )
        ficha['estado'] = pior(ficha['testes'])
        relatorio['jogos'].append(ficha)
    suspensas = {ponte.BLOQUEADO.casefold()}
    suspensas.update(
        Path(j.findtext('path')).parent.name.casefold()
        for j in jogos
        if j.get('id') == '81459'
    )
    for d in sorted(pasta.iterdir()):
        if d.name.casefold() in suspensas:
            continue
        if d.suffix.lower() == '.pc':
            if (
                d.is_symlink() or not d.is_dir()
            ) and './' + d.name not in nomes:
                registrar(
                    sistema,
                    'inventario',
                    'PENDENTE',
                    f'sem vínculo: ./{d.name}',
                )
            continue
        if d.is_symlink() or not d.is_dir():
            continue
        for arq in sorted(d.iterdir()):
            if arq.suffix.lower() != '.pc':
                continue
            relativo = './' + arq.relative_to(pasta).as_posix()
            if relativo not in nomes and (
                arq.is_symlink() or not arq.is_dir()
            ):
                registrar(
                    sistema,
                    'inventario',
                    'PENDENTE',
                    f'sem vínculo: {relativo}',
                )
    return f'{len(jogos)} entradas .pc'


def pior(itens):
    """Prioriza falhas e conserva a distinção entre bloqueio e
    falta de evidência.
    """
    estados = {i['estado'] for i in itens}
    return next(
        (
            s
            for s in (
                'FALHA',
                'BLOQUEADO',
                'PENDENTE',
                'OK',
                'NATIVO',
            )
            if s in estados
        ),
        'PENDENTE',
    )


def homologar(raiz=Path('/')):
    """Mede a instalação local sem executar o jogo, o Wine ou o
    frontend.
    """
    agora = datetime.now(timezone.utc).isoformat(timespec='seconds')
    sistema = []
    rel = dict(
        esquema=1,
        utc=agora,
        arquitetura=platform.machine(),
        sistema=sistema,
        jogos=[],
        funcional=(
            'Sem teste funcional de imagem, som, controles, '
            'saves e retorno ao menu.'
        ),
    )
    python = raiz / 'usr/bin/python3'
    testar(
        sistema,
        'python',
        lambda: exigir(
            python.is_file() and os.access(python, os.X_OK),
            'interpretador do comando ausente ou sem execução',
        ),
    )
    ponte = testar(sistema, 'ponte', lambda: ponte_local(raiz))
    pasta = raiz / 'userdata/roms/windows'
    if ponte:
        for codigo, sonda in ponte.instalacao(raiz):
            testar(sistema, codigo, sonda)
        ambiente = all(
            t['estado'] == 'OK'
            for t in sistema
            if t['codigo'] in ('versao', 'bash')
        )
        if ambiente:
            launcher = testar(
                sistema,
                'launcher',
                lambda: verificar_launcher(raiz, pasta),
            )
        else:
            launcher = None
            registrar(
                sistema,
                'launcher',
                'PENDENTE',
                'sondagem omitida sem Batocera 44 e Bash',
            )
        testar(
            sistema,
            'catalogo',
            lambda: inventariar(raiz, ponte, launcher, rel),
        )
    else:
        registrar(
            sistema,
            'catalogo',
            'PENDENTE',
            'análise interrompida sem despachante confiável',
        )
    resumo = Counter(j['estado'] for j in rel['jogos'])
    rel['resumo'] = dict(resumo)
    if not sum(n for s, n in resumo.items() if s != 'NATIVO'):
        registrar(
            sistema,
            'inventario',
            'PENDENTE',
            'nenhum encaminhador local avaliado',
        )
    resultado = pior(sistema + rel['jogos'])
    rel['resultado'] = (
        'PENDENTE' if resultado == 'BLOQUEADO' else resultado
    )
    rel['saida'] = {'OK': 0, 'PENDENTE': 3, 'FALHA': 1}[
        rel['resultado']
    ]
    return rel


def texto(rel):
    """Renderiza o mesmo resultado do JSON, com ações junto às
    falhas.
    """
    linhas = [
        'Batocera 44 | Windows | ' + rel['resultado'],
        f'{rel["utc"]} | {rel["arquitetura"]} | saída {rel["saida"]}',
        'Jogos por estado: '
        + json.dumps(rel['resumo'], ensure_ascii=False),
        rel['funcional'],
        '',
        'INSTALAÇÃO',
    ]

    def listar(itens):
        """Inclui cada teste e a ação recomendada quando aplicável."""
        for item in itens:
            detalhe = ' '.join(item['detalhe'].splitlines())
            linhas.append(
                f'  {item["estado"]} | {item["codigo"]} | {detalhe}'
            )
            if 'acao' in item:
                linhas.append('    ' + item['acao'])

    listar(rel['sistema'])
    for j in rel['jogos']:
        linhas.extend(
            [
                '',
                j['estado']
                + ' | '
                + ' '.join(j['caminho'].splitlines()),
            ]
        )
        listar(j['testes'])
    return '\n'.join(linhas) + '\n'


def salvar(raiz, rel):
    """Publica o par TXT/JSON em diretório exclusivo. Não
    reutiliza nomes.
    """
    base = seguro(
        raiz, raiz / 'userdata/system/logs/retrodata-windows'
    )
    exigir(
        (raiz / 'userdata/system').is_dir(),
        'sistema de usuário ausente',
    )
    base.mkdir(parents=True, exist_ok=True)
    chave = (
        datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ-')
        + uuid.uuid4().hex[:12]
    )
    temporario = base / ('.parcial-' + chave)
    temporario.mkdir(mode=0o700)
    for nome, conteudo in [
        (
            'diagnostico.json',
            json.dumps(rel, ensure_ascii=False, indent=2) + '\n',
        ),
        ('diagnostico.txt', texto(rel)),
    ]:
        with (temporario / nome).open(
            'x', encoding='utf-8', newline='\n'
        ) as arquivo:
            arquivo.write(conteudo)
    destino = base / chave
    publicar(temporario, destino)
    return destino


def publicar(temporario, destino):
    """Tolera bloqueios breves ao renomear no host Windows."""
    for atraso in (0.05, 0.15, 0.4, None):
        exigir(
            not destino.exists() and not destino.is_symlink(),
            'relatório já existente',
        )
        try:
            temporario.rename(destino)
            return
        except PermissionError as erro:
            if atraso is None or getattr(
                erro, 'winerror', None
            ) not in (5, 32):
                raise
            time.sleep(atraso)


def main(argv=None, raiz=Path('/')):
    """Sem --stdout, grava dois relatórios. Em erro de escrita
    preserva o JSON no terminal.
    """
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        '--stdout',
        action='store_true',
        help='somente JSON no terminal, sem gravação',
    )
    args = cli.parse_args(argv)
    rel = homologar(raiz)
    if args.stdout:
        print(json.dumps(rel, ensure_ascii=False))
    else:
        try:
            destino = salvar(raiz, rel)
        except FALHAS as erro:
            print(
                f'Não foi possível publicar o relatório: {erro}',
                file=sys.stderr,
            )
            rel.update(
                saida=1, resultado='FALHA', erro_de_gravacao=str(erro)
            )
            print(json.dumps(rel, ensure_ascii=False))
            return 1
        print(rel['resultado'], rel['resumo'])
        print('Relatórios em', destino)
    return rel['saida']


if __name__ == '__main__':
    sys.exit(main())

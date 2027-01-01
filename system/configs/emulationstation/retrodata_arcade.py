# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia.
"""Associação por conteúdo com nome curto no Batocera 44."""

import hashlib
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
import zlib
from contextlib import ExitStack, contextmanager
from pathlib import Path

CORES = {'fbneo', 'mame078plus', 'imame4all', 'mame', 'fbalpha'}
ES = 'userdata/system/configs/emulationstation'


# CRC, SHA-1 e nomes do DAT MAME 2003 Plus e 0.37b5.
LEGADO = {
    '9036d879': (
        '4f5ed7105b7128794654ce82b51723e16e389543',
        'sp-s2.sp1',
        'neo-geo.rom',
    ),
    '354029fc': (
        '4ae4bf23b4c2acff875775d4cbff5583893ce2a1',
        'sfix.sfx',
        'ng-sfix.rom',
    ),
    '97cf998b': (
        '977387a7c76ef9b21d0b01fa69830e949a9a9626',
        'mame.sm1',
        'ng-sm1.rom',
    ),
    'e09e253c': (
        '2b1c719531dac9bb503f22644e6e4236b91e7cfc',
        'mamelo.lo',
        None,
    ),
}


def planos(b):
    """Converte pixels de 4 bits nos quatro planos Neo Geo."""
    if not b or len(b) % 128:
        raise ValueError('bloco gráfico inválido')
    # O cache alterna as duas metades de cada linha 16×16.
    # Cada byte guarda dois pixels, com quatro bits por pixel.
    out = bytearray(len(b))
    for bit, lane in enumerate((0, 2, 1, 3)):
        tabela = bytes(
            ((v >> bit) & 1) | (((v >> (bit + 4)) & 1) << 1)
            for v in range(256)
        )
        for half in (0, 1):
            a = 0
            for i in range(4):
                col = b[half * 4 + i :: 8].translate(tabela)
                a |= int.from_bytes(col, 'little') << (2 * i)
            linear = a.to_bytes(len(b) // 8, 'little')
            for y in range(16):
                out[(1 - half) * 64 + y * 4 + lane :: 128] = linear[
                    y::16
                ]
    return out


def crc(b):
    """Chave de inventário de cada componente."""
    return len(b), f'{zlib.crc32(b):08x}'


def limites(tamanho, limite):
    """Recusa alocações imprevistas antes de ler o conteúdo."""
    if not 0 < tamanho <= limite:
        raise ValueError('tamanho inválido')


def ler_exato(f, n):
    """Arquivo truncado nunca produz um chip parcial."""
    b = f.read(n)
    if len(b) != n:
        raise ValueError('fim prematuro')
    return b


def segmentos(f, tag):
    """Seções MVS com nome fixo e tamanho little-endian."""
    regioes = {}
    for _ in range(8):
        cab = ler_exato(f, 260)
        nome = cab[:256].split(b'\0')[0]
        n = int.from_bytes(cab[256:], 'little')
        limites(n, 96 << 20)
        if nome in regioes:
            raise ValueError('seção repetida')
        if nome in (b'spr_usage', b'fix_usage'):
            f.seek(n, 1)
            continue
        if nome not in (b'crom', b'vrom', b'srom', b'rominfo'):
            raise ValueError('seção desconhecida')
        if nome == b'rominfo':
            limites(n, 2 << 20)
            texto = ler_exato(f, n).decode('ascii', 'replace')
            partes = re.split(r'(?m)^FILENAME\(\s*', texto)
            return regioes, next(
                (
                    p.split('END')[0]
                    for p in partes
                    if p.split(',')[0].strip() == tag
                ),
                '',
            )
        if sum(map(len, regioes.values())) + n > 144 << 20:
            raise ValueError('regiões excessivas')
        regioes[nome] = ler_exato(f, n)
    raise ValueError('sem rominfo')


def blocos_mvs(f, tag):
    """Converte só gráficos e amostras descritos no arquivo local.
    O catálogo externo decide quais componentes serão aceitos.
    """
    regioes, info = segmentos(f, tag)
    if not info or info.count('ROM') > 128:
        raise ValueError('rominfo ausente ou excessivo')
    if b'srom' in regioes:
        yield regioes[b'srom']
    gfx = planos(regioes.pop(b'crom'))
    som = regioes.get(b'vrom', b'')
    offset = 0
    orcamento = 192 << 20
    for secao in info.split('REGION(')[1:]:
        tipo = secao.split(')', 1)[0].split(',')[1].strip()
        if tipo not in ('GFX3', 'SOUND1', 'SOUND2'):
            continue
        src, passo = (gfx, 2) if tipo == 'GFX3' else (som, 1)
        partes = []
        fim = 0
        for linha in re.findall(r'\bROMX?\(([^)\n]+)\)', secao):
            campos = [int(v.strip(), 0) for v in linha.split(',')]
            cont, inicio, n, _ = campos[:4]
            if not cont:
                if partes:
                    yield b''.join(partes)
                partes = []
            limites(n, 32 << 20)
            orcamento -= n
            if orcamento < 0:
                raise ValueError('blocos excessivos')
            if passo == 1:
                inicio += offset
                fim = max(fim, inicio + n)
            if inicio < 0 or inicio + (n - 1) * passo >= len(src):
                partes = []
                continue
            partes.append(src[inicio : inicio + n * passo : passo])
        if partes:
            yield b''.join(partes)
        offset = max(offset, fim)


def membros_zip(origem, limites_zip):
    """Limita bytes e membros somados entre ZIPs CP2."""
    with zipfile.ZipFile(origem) as z:
        itens = z.infolist()
        tamanho = sum(m.file_size for m in itens)
        limites(len(itens), limites_zip[0])
        limites(tamanho, limites_zip[1])
        limites_zip[0] -= len(itens)
        limites_zip[1] -= tamanho
        for m in itens:
            if m.is_dir():
                continue
            if m.flag_bits & 1 or m.file_size > 64 << 20:
                raise ValueError('membro incompatível')
            yield z.read(m)


def abrir_fonte(p):
    """Lê os chips em memória. Nomes internos nunca viram caminhos."""
    limites(p.stat().st_size, 256 << 20)
    saldo = [4096, 256 << 20]
    with p.open('rb') as f:
        cab = f.read(264)
        tipo = cab[:4]
        if tipo == b'PK\x03\x04':
            f.seek(0)
            yield from membros_zip(f, saldo)
            return
        if tipo not in (b'MVS\0', b'CP2\0'):
            raise ValueError('formato sem decodificador')
        tamanho = int.from_bytes(cab[260:], 'little')
        limites(tamanho, 128 << 20)
        with io.BytesIO(ler_exato(f, tamanho)) as origem:
            yield from membros_zip(origem, saldo)
        if tipo == b'MVS\0':
            tag = cab[4:260].split(b'\0')[0].decode('ascii')
            yield from blocos_mvs(f, tag)
            return
        # Uma variante pode guardar o ZIP pai antes do cache gráfico.
        # Nunca procurar assinaturas PK dentro de cache ou rominfo.
        pai = f.read(260)
        if not pai or pai.split(b'\0', 1)[0] in (
            b'cache',
            b'rominfo',
        ):
            return
        if len(pai) != 260 or not re.fullmatch(
            rb'[a-z0-9_+-]{1,64}\x00+', pai[:256]
        ):
            raise ValueError('cabeçalho CP2 inválido')
        tamanho = int.from_bytes(pai[256:], 'little')
        limites(tamanho, 128 << 20)
        with io.BytesIO(ler_exato(f, tamanho)) as origem:
            if origem.read(4) != b'PK\x03\x04':
                raise ValueError('ZIP pai CP2 inválido')
            origem.seek(0)
            yield from membros_zip(origem, saldo)


def componentes(p):
    """Lê apenas chips legados identificados, sem extrair caminhos."""
    membros = {}
    with zipfile.ZipFile(p) as z:
        for item in z.infolist():
            crc = f'{item.CRC:08x}'
            if crc in LEGADO and item.file_size in (65536, 131072):
                bruto = z.read(item)
                if (
                    hashlib.sha1(
                        bruto, usedforsecurity=False
                    ).hexdigest()
                    == LEGADO[crc][0]
                ):
                    membros[crc] = bruto
    return membros


def auxiliar(pasta, nome, esperado):
    """Valida o arquivo local usado como pai ou fonte de BIOS."""
    if not isinstance(nome, str) or Path(nome).name != nome:
        raise ValueError('fonte inválida')
    p = pasta / nome
    if not local(pasta, p) or sha(p) != esperado:
        raise ValueError('dependência ausente ou divergente')
    return p


def suporte(raiz, core, dep, mapa, tmp):
    """Prepara apenas a dependência exigida na pasta da sessão."""
    pasta = raiz / 'userdata/roms/fbneo'
    if dep == 'neogeo':
        if core in ('fbneo', 'fbalpha'):
            bios = raiz / 'userdata/bios/neogeo.zip'
            if not local(raiz, bios) or sha(bios) != mapa['neogeo']:
                raise ValueError('BIOS divergente')
            if core == 'fbalpha':
                destino = tmp / 'neogeo.zip'
                shutil.copyfile(bios, destino)
                if sha(destino) != mapa['neogeo']:
                    raise ValueError('BIOS alterada durante a cópia')
            return
        fonte = auxiliar(pasta, *mapa['legado'])
        chips = componentes(fonte)
        if len(chips) != len(LEGADO):
            raise ValueError('BIOS incompleta')
        with zipfile.ZipFile(tmp / 'neogeo.zip', 'x') as z:
            for crc, bruto in chips.items():
                nome = LEGADO[crc][1 if core == 'mame078plus' else 2]
                if nome:
                    z.writestr(nome, bruto)
    elif dep is not None:
        pai, arquivo, esperado = dep
        if not re.fullmatch(r'[a-z0-9_+-]{1,64}', pai):
            raise ValueError('pai inválido')
        if (
            core == 'mame'
            and pai == 'qsound_hle'
            and arquivo == 'qsound.zip'
        ):
            pasta = raiz / 'userdata/bios'
        fonte = auxiliar(pasta, arquivo, esperado)
        destino = tmp / (pai + '.zip')
        shutil.copyfile(fonte, destino)
        if sha(destino) != esperado:
            raise ValueError('pai divergente')


def sha(p):
    """Lê um arquivo regular sem depender de metadados laterais."""
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def local(raiz, p):
    """Veda arquivos externos e links na árvore de dados."""
    return (
        p.is_relative_to(raiz)
        and p.resolve() == p
        and p.is_file()
        and p.stat().st_nlink == 1
    )


def candidatos(raiz, rom, mapa, avisos=None):
    """Seleciona rotas com núcleo disponível."""
    if mapa['versao'] != 44:
        raise ValueError('mapa incompatível')
    chave = sha(rom)
    ops = mapa['rotas'].get(chave, [])
    if not ops and avisos is not None:
        avisos.append('SHA-256 sem rota, atualizar mapa no PC')
    for core, curto, tipo, dep in ops:
        if (
            core not in CORES
            or not re.fullmatch(r'[a-z0-9_+-]{1,64}', curto)
            or tipo not in ('zip', '7z')
            or (
                not isinstance(dep, list)
                and dep not in (None, 'neogeo')
            )
        ):
            raise ValueError('rota inválida')
        biblioteca = raiz / f'usr/lib/libretro/{core}_libretro.so'
        info = raiz / f'usr/share/libretro/info/{core}_libretro.info'
        if not biblioteca.is_file() or not info.is_file():
            if avisos is not None:
                avisos.append(core + ' sem .so ou .info')
            print(f'Arcade: {core} sem .so ou .info', file=sys.stderr)
            continue
        yield core, curto + '.' + tipo, chave, dep


def argumentos(rom, args, core=None):
    """Encaminha controles e XML sem usar shell."""
    if (
        args.count('-system') != 1
        or '-rom' in args
        or '-core' in args
        or '-emulator' in args
    ):
        raise ValueError('argumentos incompatíveis')
    i = args.index('-system') + 1
    if args[i : i + 1] != ['fbneo']:
        raise ValueError('sistema incorreto')
    cmd = ['batocera-launch', '-rom', str(rom), *args]
    if core:
        cmd[i + 3] = (
            'fbneo' if core in ('fbneo', 'fbalpha') else 'mame'
        )
        cmd.extend(['-emulator', 'libretro', '-core', core])
    return cmd


def ajustados(p, alvos):
    """Reordena metades e separa bancos. Só devolve chaves do DAT."""
    tamanhos = {n for n, _ in alvos}
    pares = []
    for b in abrir_fonte(p):
        n = len(b)
        if n < 32 or n % 2:
            continue
        meio = n // 2
        if meio in tamanhos:
            for parte in (b[:meio], b[meio:]):
                if crc(parte) in alvos:
                    yield parte
        if n in tamanhos:
            troca = b[meio:] + b[:meio]
            if crc(troca) in alvos:
                yield troca
            # Cartuchos com dois pares de bancos gráficos de 2 MiB.
            # Limita memória adicional e trabalho combinatório.
            if n == 2 << 20 and len(pares) < 8:
                for outro in pares:
                    for pos in (0, meio):
                        a = b[pos : pos + meio]
                        c = outro[pos : pos + meio]
                        for unido in (a + c, c + a):
                            if crc(unido) in alvos:
                                yield unido
                pares.append(b)


def blocos_para_montagem(p, pendentes, unico):
    """Só tenta conversão após esgotar os membros diretos."""
    yield from abrir_fonte(p)
    if unico and pendentes:
        yield from ajustados(p, pendentes)


def montar(pasta, rom, receita, destino):
    """Recria só os membros do DAT em ZIP privado da sessão.
    Confere SHA-256 da origem, CRC e tamanho por chip, mais SHA-1
    quando a tabela de referência disponibiliza esse campo.
    """
    fontes, itens = receita
    if not 1 <= len(fontes) <= 5 or not 1 <= len(itens) <= 512:
        raise ValueError('limite de composição')
    total = sum(r[1] for r in itens)
    limites(total, 256 << 20)
    if shutil.disk_usage(destino.parent).free < total + (64 << 20):
        raise OSError('espaço para composição insuficiente')
    if len({r[0].casefold() for r in itens}) != len(itens):
        raise ValueError('colisão de nomes no DAT')
    pendentes = {}
    for nome, n, h, sha1 in itens:
        if (
            not nome
            or len(nome) > 160
            or nome in {'.', '..'}
            or any(x in nome for x in ('/', '\\', ':', '\0'))
        ):
            raise ValueError('nome inválido no DAT')
        pendentes.setdefault((n, h), []).append((nome, sha1))
    # Nunca carrega um segundo pacote completo em memória.
    with zipfile.ZipFile(destino, 'x') as z:
        for fonte, esperado in fontes:
            p = auxiliar(pasta, fonte or rom.name, esperado)
            for bloco in blocos_para_montagem(
                p, pendentes, len(fontes) == 1
            ):
                k = crc(bloco)
                if k not in pendentes:
                    continue
                grupo = pendentes.pop(k)
                # CRC isolado não comprova que dois chips são iguais.
                # Reúso só com SHA-1 explícito e idêntico no DAT.
                if len(grupo) > 1 and (
                    not grupo[0][1] or len({r for _, r in grupo}) > 1
                ):
                    pendentes[k] = grupo[1:]
                    grupo = grupo[:1]
                for nome, ref in grupo:
                    if (
                        ref
                        and hashlib.sha1(
                            bloco, usedforsecurity=False
                        ).hexdigest()
                        != ref
                    ):
                        raise ValueError('SHA-1 divergente: ' + nome)
                    z.writestr(zipfile.ZipInfo(nome), bloco)
            if sha(p) != esperado:
                raise ValueError('fonte alterada durante a montagem')
    if pendentes:
        raise ValueError('composição incompleta')
    with zipfile.ZipFile(destino) as z:
        if z.testzip() is not None:
            raise ValueError('falha no ZIP de sessão')


def preparar(raiz, rom, args, tmp, avisos=None):
    """Tenta núcleos na ordem do mapa até montar sessão íntegra."""
    versao = raiz / 'usr/share/batocera/batocera.version'
    if not re.match(r'^44(?:\D|$)', versao.read_text().strip()):
        raise ValueError('versão divergente')
    m = raiz / ES / 'arcade-44.json'
    if not local(raiz, m) or m.stat().st_size > 8 * 1024**2:
        raise ValueError('mapa indisponível')
    mapa = json.loads(m.read_bytes())
    for i, (core, nome, esperado, dep) in enumerate(
        candidatos(raiz, rom, mapa, avisos)
    ):
        try:
            pasta_jogo = Path(tmp) / str(i)
            pasta_jogo.mkdir()
            suporte(raiz, core, dep, mapa, pasta_jogo)
            curto = pasta_jogo / nome
            receita = mapa.get('receitas', {}).get(esperado)
            if (
                receita
                and receita[0] == core
                and receita[1] + '.zip' == nome
            ):
                montar(rom.parent, rom, receita[2:], curto)
            elif rom.suffix.lower() != curto.suffix.lower():
                raise ValueError('conversão sem receita')
            elif nome == rom.name and not dep:
                curto = rom
            else:
                shutil.copyfile(rom, curto)
                if sha(curto) != esperado:
                    raise ValueError('conteúdo alterado')
            return argumentos(curto, args, core)
        except (
            ValueError,
            KeyError,
            TypeError,
            zipfile.BadZipFile,
            zlib.error,
            IndexError,
        ) as erro:
            if avisos is not None:
                avisos.append(core + ' ' + str(erro)[:140])
            print('Arcade:', erro, file=sys.stderr)
    raise ValueError('sem correspondência, núcleo ou BIOS')


@contextmanager
def sessao(raiz, rom, args, avisos=None):
    """Retém a pasta privada até a saída. Nunca repete um jogo
    já iniciado, inclusive se o processo encerrar com erro.
    """
    pasta = raiz / 'userdata/roms/fbneo'
    if not local(pasta, rom):
        raise ValueError('caminho fora do acervo')
    cmd = argumentos(rom, args)
    with ExitStack() as pilha:
        for volume in ('tmp', 'userdata/system'):
            try:
                base = raiz / volume
                if base.resolve() != base:
                    continue
                if (
                    rom.stat().st_size + 128 * 1024**2
                    > shutil.disk_usage(base).free
                ):
                    if avisos is not None:
                        avisos.append(
                            'espaço insuficiente em ' + volume
                        )
                    continue
                tmp = pilha.enter_context(
                    tempfile.TemporaryDirectory(
                        prefix='.retrodata-arcade-', dir=base
                    )
                )
                cmd = preparar(raiz, rom, args, tmp, avisos)
                print(
                    'Arcade:',
                    cmd[-1],
                    Path(cmd[2]).name,
                    file=sys.stderr,
                )
                break
            except OSError as erro:
                if avisos is not None:
                    avisos.append(
                        'falha de armazenamento ' + str(erro.errno)
                    )
                print('Arcade:', erro, file=sys.stderr)
            except (
                ValueError,
                KeyError,
                TypeError,
                AttributeError,
            ) as erro:
                if avisos is not None and not avisos:
                    avisos.append(str(erro)[:140])
                print('Arcade:', erro, file=sys.stderr)
                break
        if '-core' not in cmd:
            print('Arcade: rota nativa', file=sys.stderr)
        yield cmd


def verificar(raiz):
    """Simula cada seleção do catálogo sem iniciar nenhum emulador."""
    from xml.etree import ElementTree as ET

    pasta = raiz / 'userdata/roms/fbneo'
    arquivo = pasta / 'gamelist.xml'
    if (
        not local(pasta, arquivo)
        or arquivo.stat().st_size > 32 * 1024**2
    ):
        raise ValueError('catálogo inválido')
    bruto = arquivo.read_bytes()
    if b'<!DOCTYPE' in bruto.upper():
        raise ValueError('DTD recusado')
    try:
        jogos = ET.fromstring(bruto.decode('utf-8-sig')).findall(
            'game'
        )
    except ET.ParseError as erro:
        raise ValueError('XML inválido') from erro
    if not jogos:
        raise ValueError('catálogo vazio')
    falhas = 0
    for jogo in jogos:
        caminho = jogo.findtext('path', '')
        item = {'arquivo': caminho, 'rota': None}
        try:
            with sessao(
                raiz, pasta / caminho, ['-system', 'fbneo']
            ) as cmd:
                if '-core' in cmd:
                    item.update(rota=cmd[-1], nome=Path(cmd[2]).name)
        except (OSError, ValueError) as erro:
            item['falha'] = str(erro)
        falhas += item['rota'] is None
        print(json.dumps(item, ensure_ascii=False))
    return 3 if falhas else 0


LOG = 'userdata/system/.retrodata-arcade.json'


def registrar(raiz, rom, core, retorno, avisos):
    """Últimos incidentes distintos. Nunca afeta o retorno do jogo."""
    try:
        p = raiz / LOG
        if p.resolve() != p or p.is_symlink():
            return
        if p.exists() and (
            not local(raiz, p) or p.stat().st_size > 512 * 1024
        ):
            return
        anterior = p.read_bytes() if p.exists() else None
        dados = (
            json.loads(anterior)
            if anterior is not None
            else {'versao': 1, 'eventos': []}
        )
        if dados.get('versao') != 1 or not isinstance(
            dados.get('eventos'), list
        ):
            return
        evento = dict(
            arquivo=rom.name,
            nucleo=core,
            retorno=retorno,
            avisos=list(dict.fromkeys(avisos))[:5],
        )
        if evento in dados['eventos']:
            return
        dados['eventos'] = [*dados['eventos'][-127:], evento]
        b = (
            json.dumps(dados, ensure_ascii=False, indent=1) + '\n'
        ).encode()
        if len(b) > 512 * 1024:
            return
        with tempfile.TemporaryDirectory(dir=p.parent) as d:
            tmp = Path(d) / 'eventos'
            tmp.write_bytes(b)
            if (
                p.resolve() == p
                and (p.read_bytes() if p.exists() else None)
                == anterior
            ):
                tmp.replace(p)
    except Exception as erro:
        print(
            'Arcade: registro indisponível',
            type(erro).__name__,
            file=sys.stderr,
        )


def executar(raiz, rom, args):
    avisos = []
    core = 'nativo'
    try:
        with sessao(raiz, rom, args, avisos) as cmd:
            if '-core' in cmd:
                core = cmd[-1]
            retorno = subprocess.run(cmd, check=False).returncode
    except (OSError, ValueError) as erro:
        registrar(
            raiz, rom, core, None, avisos + [type(erro).__name__]
        )
        raise
    if retorno or core == 'nativo':
        registrar(raiz, rom, core, retorno, avisos)
    return retorno


def main():
    """Aguarda o término do núcleo antes de liberar o ZIP privado."""
    try:
        if sys.argv[1:] == ['--verificar']:
            return verificar(Path('/'))
        rom = Path(sys.argv[1])
        args = sys.argv[2:]
        return executar(Path('/'), rom, args)
    except (OSError, ValueError, IndexError) as erro:
        print(f'Arcade: {erro}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())

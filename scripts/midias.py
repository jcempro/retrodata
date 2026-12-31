# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso sob licença, sem garantia.
"""Inventário e eleição de mídia por conteúdo, sem misturar sistemas."""
import hashlib
import os
from collections import Counter, defaultdict
from pathlib import Path

from catalogo import exigir, filho

EXTENSOES = {'.png', '.jpg', '.jpeg', '.webp', '.gif', '.bmp', '.mp4', '.m4v',
             '.mkv', '.avi', '.pdf', '.ogg', '.mp3', '.flac', '.webm'}


def assinatura(p):
    """Mede o arquivo regular sem confiar em nomes ou hashes laterais."""
    st = p.stat(follow_symlinks=False)
    exigir(p.is_file() and not p.is_symlink() and st.st_nlink <= 1, p)
    return st.st_size, st.st_mtime_ns, st.st_ino


def digest(p):
    """Calcula SHA-256 integral com conferência de estabilidade."""
    antes = assinatura(p)
    with p.open('rb') as stream:
        resultado = hashlib.file_digest(stream, 'sha256').hexdigest()
    exigir(antes == assinatura(p), f'alterado durante a leitura: {p}')
    return resultado


def formato(p):
    """Identifica PNG e JPEG pelos bytes, sem transcodificação."""
    if p.suffix.lower() not in {'.jpg', '.jpeg', '.png'}:
        return p.suffix.lower()
    with p.open('rb') as stream:
        inicio = stream.read(8)
    if inicio == b'\x89PNG\r\n\x1a\n':
        return '.png'
    if inicio.startswith(b'\xff\xd8\xff'):
        return '.jpg'
    return None


def arquivos(pasta):
    """Percorre media uma vez, com grafia física e sem seguir links."""
    raiz = pasta / 'media'
    if not raiz.exists() and not raiz.is_symlink():
        return
    todo = [raiz]
    while todo:
        base = todo.pop()
        exigir(not (base.is_symlink() or base.is_junction() or base.is_mount()
                    or (base / '.git').exists()), f'fronteira: {base}')
        with os.scandir(base) as lista:
            for ent in lista:
                p = Path(ent.path)
                exigir(not ent.is_symlink() and not p.is_junction(), p)
                if ent.is_dir():
                    todo.append(p)
                elif p.suffix.lower() in EXTENSOES:
                    st = ent.stat(follow_symlinks=False)
                    exigir(ent.is_file() and st.st_nlink <= 1, p)
                    yield './' + p.relative_to(pasta).as_posix(), st.st_size


def planejar(pasta, catalogo, eventos, formatos=False, inventario=False, rastreados=None):
    """Devolve remapeamentos, correções de extensão e candidatos a reserva.

    Apenas caminhos ativos disputam a eleição. Um recurso inativo nunca
    substitui um ativo. A mesma imagem em sistemas diferentes continua local.
    """
    refs = Counter()
    campos = []
    for campo in catalogo.campos:
        _, tag, texto, *_ = campo
        if tag != 'path' and texto.startswith('./media/'):
            exigir('..' not in texto.split('/') and '\\' not in texto, texto)
            if Path(texto).suffix.lower() in EXTENSOES:
                campos.append(campo)
                refs[texto] += 1

    fisicos = dict(arquivos(pasta))
    exigir(len({p.casefold() for p in fisicos}) == len(fisicos),
           f'conflito de caixa: {pasta}')
    faltam = refs.keys() - fisicos.keys()
    exigir(not faltam, f'{pasta}: referências ausentes {sorted(faltam)[:5]}')
    candidatos = fisicos if inventario else refs
    tamanhos = Counter(fisicos[n] for n in candidatos)
    grupos = defaultdict(list)
    mudancas, extensoes, reservas = {}, [], []
    for nome in sorted(candidatos):
        caminho = pasta / nome
        tamanho = fisicos[nome]
        if not tamanho:
            eventos.append(['vazio', nome])
            continue
        real = formato(caminho)
        if not real:
            eventos.append(['revisar-formato', nome])
            continue
        incorreto = caminho.suffix.lower().replace('.jpeg', '.jpg') != real
        if incorreto:
            eventos.append(['extensao', nome, real])
        if tamanhos[tamanho] == 1 and not incorreto:
            continue
        h = digest(caminho)
        grupos[h].append((nome, real, incorreto))

    for h, grupo in grupos.items():
        ativos = [n for n, _, erro in grupo if n in refs and not erro]
        if len(grupo) > 1:
            eventos.append(['mesmo-conteudo', h, [n for n, _, _ in grupo]])
        if not ativos:
            # A extensão muda somente se a operação for explícita e inequívoca.
            errados = [(n, ext) for n, ext, erro in grupo if erro and n in refs]
            if not formatos or len(errados) != 1:
                continue
            nome, ext = errados[0]
            destino = nome.rsplit('.', 1)[0] + ext
            exigir(not (pasta / destino).exists(), f'colisão: {destino}')
            extensoes.append((pasta / nome, pasta / destino, h))
            mudancas[nome] = destino
            continue

        def ordem(n):
            """Prefere nome com o sufixo do conteúdo e mais vínculos estáveis."""
            canonico = Path(n).stem.upper().endswith('-' + h[-12:].upper())
            # Um vínculo já disponível no Git não pode passar a depender
            # exclusivamente de um arquivo ignorado em outra instalação.
            local = rastreados is not None and (pasta / n) not in rastreados
            return local, not canonico, -refs[n], len(n), n

        manter = min(ativos, key=ordem)
        for nome, _, _ in grupo:
            if nome == manter:
                continue
            if nome in refs:
                mudancas[nome] = manter
                eventos.append(['unificar', nome, manter, h])
            reservas.append((pasta / nome, pasta / manter, h))

    for campo in campos:
        if campo[2] in mudancas:
            catalogo.editar(campo, mudancas[campo[2]])
    return mudancas, extensoes, reservas


def protegidos(pasta, caminhos, xml_final):
    """Conserva cópias usadas por outros catálogos, exportações e controles."""
    nomes = {p.name.casefold() for p in caminhos}
    usados = set()
    referencias = list(pasta.iterdir())
    colecoes = filho(pasta.parents[1], 'system/configs/emulationstation/collections')
    if colecoes.is_dir():
        referencias.extend(colecoes.glob('*.cfg'))
    for arquivo in referencias:
        if arquivo.suffix.lower() not in {
                '.xml', '.csv', '.txt', '.cfg', '.ini', '.json', '.m3u'}:
            continue
        exigir(not arquivo.is_symlink() and arquivo.is_file(), arquivo)
        if arquivo.name == 'gamelist.xml':
            from xml.etree import ElementTree
            raiz = ElementTree.fromstring(xml_final)
            texto = '\n'.join(raiz.itertext()).casefold() + '\n' + xml_final.decode('utf-8-sig').casefold()
        else:
            texto = arquivo.read_text('utf-8-sig').casefold()
        # O índice por nome também preserva homônimos de subpastas diferentes.
        for nome in nomes - usados:
            if nome in texto or nome.replace('&', '&amp;') in texto:
                usados.add(nome)
    return {p for p in caminhos if p.name.casefold() in usados
            or p.with_name(p.name + '.sha256').exists()}

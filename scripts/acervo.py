# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso sob licença, sem garantia.
"""Manutenção do retrodata. Modo padrão de leitura, sem acesso à rede."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import uuid
from collections import Counter
from pathlib import Path

from catalogo import Catalogo, datas, derivados, exigir, filho, fontes, metadados_locais
from midias import digest, planejar, protegidos

RAIZ = Path(__file__).resolve().parents[1]


def verificar_pares(pares):
    """Revalida somente os participantes da transação antes de alterar vínculos."""
    vistos = {}
    for origem, destino, h in pares:
        for p in (origem, destino):
            if p not in vistos:
                vistos[p] = digest(p)
            exigir(vistos[p] == h, f'conteúdo mudou: {p}')


def gravar(caminho, dados, anterior):
    """Troca atômica no mesmo volume, com detecção de edição concorrente."""
    tmp = caminho.with_name('.retrodata-' + uuid.uuid4().hex + '.tmp')
    with tmp.open('xb') as f:
        f.write(dados)
        f.flush()
        os.fsync(f.fileno())
    try:
        exigir(caminho.read_bytes() == anterior, f'edição concorrente: {caminho}')
        os.replace(tmp, caminho)
    finally:
        tmp.unlink(missing_ok=True)


def transacao(raiz, textos, formatos, reservas, pares, controles=()):
    """Serializa os escritores locais e preserva o marcador em interrupções."""
    if not (textos or formatos or reservas or controles):
        return None
    local = filho(raiz, '.retrodata-local')
    local.mkdir(exist_ok=True)
    lock = local / 'em-aplicacao'
    with lock.open('x') as f:
        f.write(str(os.getpid()))
    lote = aplicar(raiz, textos, formatos, reservas, pares, controles)
    lock.unlink()
    print('Backup', lote.relative_to(raiz))
    return lote


def aplicar(raiz, textos, formatos, reservas, pares, controles=()):
    """Guarda as entradas e o plano antes do primeiro efeito. Reverte falhas."""
    if not (textos or formatos or reservas or controles):
        return None
    local = filho(raiz, '.retrodata-local')
    local.mkdir(exist_ok=True)
    lote = local / uuid.uuid4().hex
    lote.mkdir()
    verificar_pares(pares)
    plano = []
    for p, antes, depois in textos:
        destino = lote / p.relative_to(raiz)
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(antes)
        exigir(destino.read_bytes() == antes == p.read_bytes(), p)
        plano.append(['texto', p.relative_to(raiz).as_posix(),
                      hashlib.sha256(antes).hexdigest(), hashlib.sha256(depois).hexdigest()])
    for op, grupo in [('formato', formatos), ('reserva', reservas), ('controle', controles)]:
        for src, dst, h in grupo:
            plano.append([op, src.relative_to(raiz).as_posix(), dst.relative_to(raiz).as_posix(), h])
    (lote / 'plano.json').write_text(json.dumps(plano, indent=2), encoding='utf-8')
    escritos, criados, movidos = [], [], []
    try:
        # O original continua disponível para o histórico e o rollback.
        for src, dst, h in formatos:
            exigir(digest(src) == h, src)
            with src.open('rb') as entrada, dst.open('xb') as saida:
                criados.append(dst)
                shutil.copyfileobj(entrada, saida)
            exigir(digest(dst) == h, dst)
        for p, antes, depois in textos:
            gravar(p, depois, antes)
            escritos.append((p, antes, depois))
            exigir(p.read_bytes() == depois, p)
        for src, manter, h in controles:
            destino = lote / src.relative_to(raiz)
            destino.parent.mkdir(parents=True, exist_ok=True)
            exigir(not destino.exists() and not src.with_suffix('').exists(), src)
            exigir(digest(src) == h and manter.is_file(), src)
            src.rename(destino)
            movidos.append((destino, src))
            exigir(digest(destino) == h, destino)
        for src, manter, h in reservas:
            destino = lote / src.relative_to(raiz)
            destino.parent.mkdir(parents=True, exist_ok=True)
            exigir(not destino.exists() and digest(manter) == digest(src) == h, src)
            src.rename(destino)
            movidos.append((destino, src))
            exigir(digest(destino) == h, destino)
        (lote / 'concluido').touch()
    except BaseException:
        for destino, src in reversed(movidos):
            exigir(not src.exists(), src)
            destino.rename(src)
        for p, antes, depois in reversed(escritos):
            gravar(p, antes, depois)
        for p in criados:
            p.rename(lote / ('incompleto-' + uuid.uuid4().hex))
        raise
    return lote


def rastreados(raiz):
    """Uma falha de Git impede o recolhimento de arquivos."""
    saida = subprocess.check_output(['git', 'ls-files', '-z', '--', 'roms'],
                                    cwd=raiz, timeout=30)
    return {raiz / nome for nome in saida.decode('utf-8').split('\0') if nome}


def executar(raiz, args):
    """Planeja todos os sistemas selecionados antes de qualquer gravação."""
    roms = filho(raiz, 'roms')
    sistemas = {p.name for p in roms.iterdir() if not p.is_symlink() and not p.is_junction()
                and p.is_dir() and (p / 'gamelist.xml').is_file()}
    selecao = set(args.sistema or sistemas)
    exigir(selecao and selecao <= sistemas, 'sistema sem catálogo ou raiz inválida')
    origem = filho(raiz, 'config/fontes.json')
    bruto = origem.read_bytes()
    config = json.loads(bruto.decode('utf-8-sig'))
    indice = fontes(origem, config)
    tracked = rastreados(raiz) if args.recolher or (args.midias and (raiz / '.git').exists()) else set()
    textos, formatos, reservas, pares, relatorio = [], [], [], [], {}
    if args.consultar_steam or args.consultar_wikidata:
        from fontes_abertas import consultar_wikidata
        from consultar_steam import consultar
        # AppIDs são fornecidos pelo operador. Nenhuma busca aproximada.
        cache = {}
        for item in indice.values():
            if item['sistema'] not in selecao or item.get('data') is not None:
                continue
            url = item['origem']
            if url.startswith('https://www.wikidata.org/'):
                if not args.consultar_wikidata:
                    continue
                cache[url], item['revisao'] = consultar_wikidata(item)
            elif not args.consultar_steam:
                continue
            elif url not in cache:
                cache[url] = consultar(url)
            item['data'] = cache[url]
            print(url, item['data'])
        if cache:
            novo = (json.dumps(config, indent=2, ensure_ascii=False) + '\n').encode()
            textos.append((origem, bruto, novo))
    for sistema in sorted(selecao):
        pasta = filho(roms, sistema)
        xml = filho(pasta, 'gamelist.xml')
        cat = Catalogo(xml.read_bytes())
        eventos = []
        datas_xml = datas(cat, sistema, indice, eventos)
        if args.completar:
            metadados_locais(pasta, cat, eventos)
        mapa = {}
        if args.midias:
            mapa, extensoes, candidatos = planejar(
                pasta, cat, eventos, args.formatos, args.inventario or args.recolher, tracked)
            formatos.extend(extensoes)
            pares.extend(par for par in candidatos
                         if './' + par[0].relative_to(pasta).as_posix() in mapa)
            if args.recolher:
                # Nunca recolhe uma cópia por mera ausência de referência.
                outros = protegidos(pasta, [src for src, _, _ in candidatos], cat.resultado())
                for src, manter, h in candidatos:
                    canonico = src.stem.upper().endswith('-' + h[-12:].upper())
                    if src in tracked or src in outros or canonico:
                        eventos.append(['preservar', src.relative_to(raiz).as_posix()])
                    else:
                        reservas.append((src, manter, h))
                        eventos.append(['reservar', src.relative_to(raiz).as_posix()])
        saidas = [(xml, cat.bruto, cat.resultado())]
        saidas.extend(derivados(pasta, cat, datas_xml, mapa, eventos))
        textos.extend(t for t in saidas if t[1] != t[2])
        relatorio[sistema] = eventos
        print(sistema, len(cat.games), dict(Counter(e[0] for e in eventos)), flush=True)
    if args.relatorio:
        local = filho(raiz, '.retrodata-local')
        local.mkdir(exist_ok=True)
        path = local / ('relatorio-' + uuid.uuid4().hex + '.json')
        path.write_text(json.dumps(relatorio, indent=2, ensure_ascii=False), encoding='utf8')
        print(path.relative_to(raiz))
    total = len(textos) + len(formatos) + len(reservas)
    if args.aplicar and total:
        transacao(raiz, textos, formatos, reservas, pares)
    print('Aplicações' if args.aplicar else 'Alterações previstas', total)
    return total


def argumentos(argv):
    """Só --aplicar autoriza escrita no acervo."""
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--sistema', action='append', help='nome exato, repetível')
    cli.add_argument('--consultar-wikidata', action='store_true', help='datas com plataforma e país explícitos')
    cli.add_argument('--consultar-steam', action='store_true', help='buscar datas sem cache por AppID configurado')
    cli.add_argument('--completar', action='store_true', help='importar campos ausentes do TXT local')
    cli.add_argument('--midias', action='store_true', help='unificar referências por SHA-256')
    cli.add_argument('--inventario', action='store_true', help='incluir cópias desvinculadas')
    cli.add_argument('--formatos', action='store_true', help='ajustar PNG/JPEG conferidos')
    cli.add_argument('--recolher', action='store_true', help='mover redundâncias livres para reserva local')
    cli.add_argument('--relatorio', action='store_true', help='salvar detalhes locais, inclusive na simulação')
    cli.add_argument('--aplicar', action='store_true', help='efetivar com backup local')
    args = cli.parse_args(argv)
    args.midias |= args.formatos or args.inventario or args.recolher
    return args


if __name__ == '__main__':
    try:
        executar(RAIZ, argumentos(sys.argv[1:]))
    except Exception as erro:
        sys.exit(f'Falha no acervo: {erro}')

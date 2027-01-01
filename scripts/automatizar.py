# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia.
"""Monitor local de arcade e da entrada de mídias. Sem rede."""

import argparse
import hashlib
import json
import os
import sys
import time
from collections import Counter
from contextlib import contextmanager
from pathlib import Path

import arcade
import entrada
import recompor
from catalogo import exigir, filho
from midias import arquivos, assinatura, digest

LOCAL = '.retrodata-local/'
ES = 'system/configs/emulationstation/'
MAPA = ES + 'arcade-44.json'
REL = LOCAL + 'rotas-44.json'
PYZ = LOCAL + 'retrodata44.pyz'
ESTADO = LOCAL + 'monitor-44.json'
ROMS = 'roms/fbneo'
CODIGO = (
    'arcade.py',
    'catalogo.py',
    'midias.py',
    'recompor.py',
    'entrada.py',
    'automatizar.py',
)


def chave(valor):
    return hashlib.sha256(arcade.serializar(valor)).hexdigest()


def ler(p):
    return p.read_bytes() if p.exists() else None


def resumo(p):
    return digest(p) if p.exists() else None


def marcas(raiz):
    """Atributos disparam a auditoria, nunca autorizam uma rota."""
    pasta = filho(raiz, ROMS)
    inventario = []
    with os.scandir(pasta) as entradas:
        for arq in entradas:
            if Path(arq.name).suffix.lower() not in {
                '.zip',
                '.7z',
                '.mvs',
                '.cp2',
                '.chd',
            }:
                continue
            st = arq.stat(follow_symlinks=False)
            exigir(
                arq.is_file(follow_symlinks=False)
                and not arq.is_symlink(),
                arq.name,
            )
            inventario.append((arq.name, st.st_size, st.st_mtime_ns))
    fontes = ['bios/neogeo.zip', 'bios/qsound.zip']
    fontes.extend(LOCAL + d[0] for d in arcade.DATS.values())
    fontes.extend(
        LOCAL + 'verificacao-v44/' + n for n in recompor.EXTRAS
    )
    for nome in fontes:
        p = filho(raiz, nome)
        inventario.append(
            (nome, *assinatura(p)[:2]) if p.exists() else (nome, None)
        )
    for nome in [
        ROMS + '/gamelist.xml',
        'config/bios-44.json',
        'config/arcade-opcionais-44.json',
        ES + 'retrodata_arcade.py',
        *('scripts/' + n for n in CODIGO),
    ]:
        inventario.append((nome, digest(filho(raiz, nome))))
    from perfil_tv import EXTRAS

    codigo = [
        digest(filho(raiz, n))
        for n in (
            ES + 'perfil_tv.py',
            ES + 'retrodata_arcade.py',
            ES + 'es_systems_retrodata_arcade.cfg',
            *EXTRAS.values(),
        )
    ]
    codigo.append(hashlib.sha256(arcade.versoes(raiz)).hexdigest())
    return {
        'acervo': chave(sorted(inventario)),
        'instalador': chave(codigo),
        'mapa': resumo(filho(raiz, MAPA)),
        'relatorio': resumo(filho(raiz, REL)),
        'pacote': resumo(filho(raiz, PYZ)),
    }


def decidir(antes, agora, forcar=False):
    if forcar or any(
        not agora[k] or antes.get(k) != agora[k]
        for k in ('acervo', 'mapa', 'relatorio')
    ):
        return 'recalcular'
    if any(
        not agora[k] or antes.get(k) != agora[k]
        for k in ('instalador', 'pacote')
    ):
        return 'empacotar'
    return 'sem mudança'


@contextmanager
def trava(raiz):
    """Trava liberada pelo SO ao encerrar o monitor."""
    p = filho(raiz, LOCAL + 'monitor-44.lock')
    p.parent.mkdir(exist_ok=True)
    with p.open('a+b') as f:
        try:
            if os.name == 'nt':
                import msvcrt

                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as erro:
            raise RuntimeError(
                'monitor ocupado ou trava indisponível'
            ) from erro
        yield


def publicar(raiz, novos, originais):
    """Troca em lote com compensação se uma das gravações falhar."""
    feitos = []
    try:
        for nome, b in novos.items():
            p = filho(raiz, nome)
            if b != originais[nome]:
                arcade.salvar(p, b, originais[nome])
                feitos.append((p, nome))
            exigir(ler(p) == b, 'arquivo divergente ' + nome)
    except BaseException as falha:
        erros = []
        for p, nome in reversed(feitos):
            try:
                if originais[nome] is None:
                    exigir(
                        ler(p) == novos[nome], 'edição concorrente'
                    )
                    p.unlink()
                else:
                    arcade.salvar(p, originais[nome], novos[nome])
            except Exception as erro:
                erros.append(str(erro))
        if erros:
            raise RuntimeError(
                'reversão incompleta ' + str(erros)
            ) from falha
        raise


def cobertura(antes, depois):
    """A atualização automática não pode remover alternativas."""
    for h, ops in antes['rotas'].items():
        atuais = depois['rotas'].get(h, [])
        exigir(
            all(r in atuais for r in ops), 'alternativa removida ' + h
        )
    exigir(
        antes.get('receitas', {}).keys() <= depois['receitas'].keys(),
        'receita removida',
    )


def atualizar(raiz, marca, acao):
    originais = {
        n: ler(filho(raiz, n)) for n in (MAPA, REL, PYZ, ESTADO)
    }
    novos = {}

    def montar(mapa, rel):
        if originais[MAPA]:
            cobertura(json.loads(originais[MAPA]), mapa)
        novos[MAPA] = arcade.serializar(mapa)
        novos[REL] = arcade.serializar(rel)

    if acao == 'recalcular':
        arcade.rotas(
            raiz, gravar=True, recompor=True, entregar=montar
        )
        exigir(MAPA in novos and REL in novos, 'sem resultado')
    novos[PYZ] = arcade.pacote(raiz, mapa=novos.get(MAPA))
    exigir(marcas(raiz) == marca, 'entrada mudou durante o lote')
    final = marca.copy()
    for nome, k in (
        (MAPA, 'mapa'),
        (REL, 'relatorio'),
        (PYZ, 'pacote'),
    ):
        if nome in novos:
            final[k] = hashlib.sha256(novos[nome]).hexdigest()
    novos[ESTADO] = arcade.serializar(final)
    publicar(raiz, novos, originais)


def plano(raiz, forcar):
    atual = marcas(raiz)
    try:
        salvo = json.loads(ler(filho(raiz, ESTADO)) or b'{}')
    except (ValueError, UnicodeError):
        salvo = {}
    return atual, decidir(
        salvo if isinstance(salvo, dict) else {}, atual, forcar
    )


def fila(raiz):
    """Somente sistemas com catálogo e recebimentos reconhecidos."""
    base = filho(raiz, LOCAL + 'entrada')
    if not base.exists():
        return
    for sub in sorted(base.iterdir()):
        sistema = sub.name
        pasta = filho(base, sistema)
        if not pasta.is_dir():
            continue
        xml = filho(raiz, 'roms/' + sistema + '/gamelist.xml')
        exigir(xml.is_file(), 'sistema sem catálogo ' + sistema)
        midias = sorted(
            (n, *assinatura(filho(pasta, n))[:2])
            for n, _ in arquivos(pasta)
        )
        if midias:
            yield (
                sistema,
                chave(
                    [
                        midias,
                        digest(xml),
                        resumo(filho(pasta, 'manifesto.json')),
                    ]
                ),
            )


def triagem(raiz, sistema):
    itens = list(entrada.comparar(raiz, sistema))
    resultado = dict(Counter(i['acao'] for i in itens))
    if filho(
        raiz, LOCAL + 'entrada/' + sistema + '/manifesto.json'
    ).is_file():
        _, total = entrada.importar(
            raiz, sistema, itens, aplicar=False
        )
        resultado['alterações previstas'] = total
    return dict(resumo=resultado, itens=itens)


def emitir(**dados):
    print(json.dumps(dados, ensure_ascii=False), flush=True)


def ciclo(raiz, args, vistas):
    codigo = 0
    try:
        atuais = dict(fila(raiz))
        for sistema in set(vistas) - atuais.keys():
            del vistas[sistema]
        for sistema, marca in atuais.items():
            if vistas.get(sistema) == marca and not args.forcar:
                continue
            try:
                if args.aplicar:
                    time.sleep(args.estabilizar)
                    exigir(
                        dict(fila(raiz)).get(sistema) == marca,
                        'mídias em trânsito',
                    )
                dados = triagem(raiz, sistema)
                if args.aplicar:
                    exigir(
                        dict(fila(raiz)).get(sistema) == marca,
                        'lote alterado',
                    )
                    arcade.publicar(
                        filho(
                            raiz,
                            LOCAL + 'triagem-' + sistema + '.json',
                        ),
                        dados,
                    )
                emitir(sistema=sistema, **dados['resumo'])
                vistas[sistema] = marca
            except Exception as erro:
                emitir(sistema=sistema, erro=str(erro))
                codigo = 1
    except Exception as erro:
        emitir(fila=str(erro))
        codigo = 1
    marca, acao = plano(raiz, args.forcar)
    if acao != 'sem mudança':
        emitir(arcade=acao, aplicar=args.aplicar)
        if args.aplicar:
            time.sleep(args.estabilizar)
            exigir(marcas(raiz) == marca, 'arquivos em trânsito')
            atualizar(raiz, marca, acao)
            emitir(arcade='publicado', pacote=PYZ)
        else:
            codigo = codigo or 3
    elif not args.observar:
        emitir(arcade=acao)
    return codigo


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--aplicar', action='store_true')
    cli.add_argument('--observar', action='store_true')
    cli.add_argument('--forcar', action='store_true')
    cli.add_argument('--intervalo', type=int, default=90)
    cli.add_argument('--estabilizar', type=int, default=5)
    args = cli.parse_args()
    if args.intervalo < 15 or args.estabilizar < 1:
        cli.error('intervalo mínimo 15 s, estabilização mínima 1 s')
    if args.observar and (args.forcar or not args.aplicar):
        cli.error('--observar exige --aplicar e exclui --forcar')
    raiz = arcade.RAIZ
    vistas = {}
    espera = args.intervalo
    codigo_fonte = [
        digest(filho(raiz, 'scripts/' + n)) for n in CODIGO
    ]
    if args.observar:
        emitir(monitor='ativo', intervalo=espera, parar='Ctrl+C')
    while True:
        try:
            if codigo_fonte != [
                digest(filho(raiz, 'scripts/' + n)) for n in CODIGO
            ]:
                emitir(erro='scripts alterados, reinicie o monitor')
                return 1
            if args.aplicar:
                with trava(raiz):
                    codigo = ciclo(raiz, args, vistas)
            else:
                codigo = ciclo(raiz, args, vistas)
        except Exception as erro:
            emitir(erro=str(erro))
            codigo = 1
        if not args.observar:
            return codigo
        espera = (
            min(espera * 2, max(900, args.intervalo))
            if codigo
            else args.intervalo
        )
        time.sleep(espera)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print('Monitor encerrado.')

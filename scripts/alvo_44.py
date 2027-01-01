# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia.
"""Agente transitório entregue pelo SSH autenticado."""

import base64
import contextlib
import hashlib
import io
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
import types
import uuid
import zipfile
from pathlib import Path

NOME = 'Retrodata44'
LIMITE = 1 << 20


def exigir(ok, motivo):
    if not ok:
        raise ValueError(motivo)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def controle(acao):
    arg = 'user' if acao == 'list' else NOME
    p = subprocess.run(
        ['/usr/bin/batocera-services', acao, arg],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        check=True,
        timeout=30,
        env=dict(PATH='/usr/bin:/bin:/usr/sbin:/sbin', LC_ALL='C'),
    )
    if acao == 'list':
        linhas = [
            linha
            for linha in p.stdout.decode().splitlines()
            if linha.startswith(NOME + ';')
        ]
        exigir(
            linhas in ([NOME + ';*'], [NOME + ';-']),
            'registro_ambiguo',
        )
        return linhas == [NOME + ';*']


def verificar(raiz):
    v = (raiz / 'usr/share/batocera/batocera.version').read_text()
    exigir(
        sys.platform == 'linux'
        and platform.machine() == 'x86_64'
        and re.match(r'^44(?:\D|$)', v.strip()),
        'alvo_incompativel',
    )
    pasta = raiz / 'userdata/system'
    exigir(
        pasta.resolve() == pasta and pasta.is_dir(), 'pasta_invalida'
    )
    exigir(
        os.access(raiz / 'usr/bin/batocera-services', os.X_OK),
        'servicos_ausentes',
    )
    return pasta


def checar_log(log, anterior, digest):
    atual = json.loads(log)['ultima']
    exigir(
        atual['rapido'] is False
        and atual['pacote'] == digest
        and re.fullmatch('[a-f0-9]{32}', atual['id'])
        and atual['id'] != anterior,
        'relatorio_antigo',
    )
    exigir(
        any(
            i['codigo'] == 'servico' and i['estado'] == 'OK'
            for i in atual['itens']
        ),
        'servico_divergente',
    )
    return atual['id']


def implantar(tv, h, raiz, b, privado, servicos=controle):
    """Aplica só o pacote e o serviço. Valida antes de confirmar."""
    dados = raiz / 'userdata'
    p = tv.arquivo(dados, tv.PACOTE)
    exigir(
        tv.PACOTE == h.PACOTE and sha(b) == sha(privado.read_bytes()),
        'integridade',
    )
    a = h.Auditoria(tv, privado, raiz)
    a.alvo()
    a.disco()
    a.integridade()
    a.integro = True
    a.exigir_ocioso()
    arq = tv.arquivo(dados, h.LOG)
    velho = tv.ler(arq)
    h.anterior(velho)
    anterior = json.loads(velho)['ultima']['id'] if velho else None
    antigo = tv.ler(p)
    if antigo is not None and antigo != b:
        with zipfile.ZipFile(io.BytesIO(antigo)) as z:
            exigir(
                set(tv.ARCADE + ['__main__.py']) <= set(z.namelist()),
                'pacote_desconhecido',
            )
    if antigo != b:
        a.mudancas[tv.PACOTE] = (p, antigo, b)
    a.pacote = p
    a.servico(True)
    conf = tv.arquivo(dados, tv.CONF)
    exigir(tv.ler(conf) is not None, 'configuracao_ausente')
    reserva = tv.aplicar(dados, a.mudancas)
    ativando = False
    try:
        if not servicos('list'):
            ativando = True
            servicos('enable')
        exigir(servicos('list'), 'ativacao')
        exigir(tv.ler(p) == b, 'pacote_modificado')
        args = types.SimpleNamespace(
            rapido=False,
            corrigir=False,
            leve=False,
            instalar_servico=False,
        )
        with (
            open(os.devnull, 'w') as n,
            contextlib.redirect_stdout(n),
            contextlib.redirect_stderr(n),
        ):
            rc = h.executar(tv, p, args, raiz)
        exigir(rc in (0, 1, 3), 'homologacao')
        log = tv.ler(arq)
        ident = checar_log(log, anterior, sha(b))
        exigir(
            servicos('list')
            and tv.ler(p) == b
            and tv.ler(tv.arquivo(dados, tv.SERVICO))
            == h.servico(sha(b)),
            'revalidacao',
        )
        return dict(
            id=ident,
            reserva=reserva,
            saida=rc,
            log=sha(log),
            pacote=sha(b),
        ), log
    except BaseException:
        try:
            if ativando:
                servicos('disable')
                exigir(not servicos('list'), 'desativacao')
        finally:
            if reserva:
                tv.restaurar(dados, raiz / 'boot', reserva)
        raise


def carregar(b, raiz):
    # A cópia privada evita trocar o programa pela rede após o hash.
    with tempfile.TemporaryDirectory(dir='/tmp') as d:
        p = Path(d) / 'retrodata44.pyz'
        p.write_bytes(b)
        sys.path.insert(0, str(p))
        try:
            tv = types.ModuleType('perfil_tv')
            with zipfile.ZipFile(p) as z:
                exec(
                    compile(
                        z.read('__main__.py'), 'perfil_tv.py', 'exec'
                    ),
                    vars(tv),
                )
            import homologar_44 as h

            return implantar(tv, h, raiz, b, p)
        finally:
            sys.path.pop(0)


def enviar(**dados):
    print(json.dumps(dados), flush=True)


def receber():
    b = sys.stdin.buffer.readline(2 * LIMITE)
    exigir(b.endswith(b'\n'), 'canal')
    return json.loads(b)


def sessao():
    import fcntl

    raiz = Path('/')
    pasta = verificar(raiz)
    fd = os.open(pasta, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        nonce = uuid.uuid4().hex
        enviar(pronto=nonce)
        pedido = receber()
        digest = pedido['sha']
        exigir(re.fullmatch('[a-f0-9]{64}', digest), 'digest')
        b = None
        if pedido['share']:
            p = pasta / ('.retrodata-' + nonce + '.tmp')
            try:
                if (
                    p.resolve() == p
                    and p.is_file()
                    and p.stat().st_size <= LIMITE
                ):
                    with p.open('rb') as f:
                        b = f.read(LIMITE + 1)
            except OSError:
                pass
        via = 'SHARE'
        if not b or sha(b) != digest:
            via = 'SSH'
            enviar(enviar=True)
            b = base64.b64decode(receber()['pacote'], validate=True)
        exigir(
            0 < len(b) <= LIMITE and sha(b) == digest, 'integridade'
        )
        enviar(instalando=via)
        recibo, log = carregar(b, raiz)
        enviar(**recibo)
        if receber()['recuperar']:
            enviar(dados=base64.b64encode(log).decode())
    finally:
        os.close(fd)


if __name__ == '__main__':
    try:
        sessao()
    except Exception as e:
        motivo = (
            str(e)
            if isinstance(e, ValueError)
            and re.fullmatch('[a-z_]{2,40}', str(e))
            else type(e).__name__
        )
        enviar(erro=motivo)
        sys.exit(2)

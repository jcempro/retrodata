# JeanCarloEM · https://github.com/jcempro/retrodata · RCF.md
# MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia.
"""Instala, habilita, homologa e recolhe pelo Windows."""

import argparse
import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
from pathlib import Path

import arcade
import diagnostico as pc
from catalogo import exigir, filho

ROOT = pc.ROOT
COMANDO = (
    "/usr/bin/python3 -I -B -u -c 'import base64,sys;"
    'exec(compile(base64.b64decode(sys.stdin.buffer.readline()),'
    '"alvo_44.py","exec"))\''
)


def ssh():
    candidatos = [
        Path(os.environ.get('SystemRoot', 'C:/Windows'))
        / 'System32/OpenSSH/ssh.exe',
        Path(os.environ.get('ProgramFiles', 'C:/Program Files'))
        / 'Git/usr/bin/ssh.exe',
    ]
    if os.name != 'nt' and shutil.which('ssh'):
        candidatos.append(Path(shutil.which('ssh')))
    for p in candidatos:
        if p.is_file():
            return str(p)
    raise ValueError(
        'Instale o cliente OpenSSH ou o Git para Windows.'
    )


def destino(host):
    exigir(
        len(host) <= 253
        and all(
            re.fullmatch(
                r'[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?', p
            )
            for p in host.split('.')
        ),
        'Nome ou IPv4 inválido.',
    )
    return Path(rf'\\{host}\share\system')


def argumentos(host, interativo):
    destino(host)
    return [
        ssh(),
        '-T',
        '-o',
        'ConnectTimeout=12',
        '-o',
        'ServerAliveInterval=15',
        '-o',
        'ServerAliveCountMax=3',
        '-o',
        'ForwardAgent=no',
        '-o',
        'ClearAllForwardings=yes',
        '-o',
        'BatchMode=' + ('no' if interativo else 'yes'),
        '-o',
        'StrictHostKeyChecking=' + ('ask' if interativo else 'yes'),
        'root@' + host,
        COMANDO,
    ]


def enviar(p, **doc):
    p.stdin.write(json.dumps(doc).encode() + b'\n')
    p.stdin.flush()


def receber(p):
    linha = p.stdout.readline(2 << 20)
    exigir(
        linha.endswith(b'\n'),
        'SSH interrompido. Confira rede, chave e autenticação.',
    )
    d = json.loads(linha)
    if 'erro' in d:
        exigir(
            re.fullmatch('[a-zA-Z_]{1,48}', d['erro']), 'Erro remoto.'
        )
        raise ValueError('Etapa remota interrompida. ' + d['erro'])
    return d


def sha(b):
    return hashlib.sha256(b).hexdigest()


def conferir(b, recibo, digest):
    exigir(sha(b) == recibo['log'], 'Log divergente.')
    r = pc.validar(b)['ultima']
    exigir(
        r['id'] == recibo['id']
        and not r['rapido']
        and r['pacote'] == digest == recibo['pacote'],
        'Relatório de outra execução.',
    )
    exigir(
        any(
            i['codigo'] == 'servico' and i['estado'] == 'OK'
            for i in r['itens']
        ),
        'Serviço não confirmado.',
    )
    status = {i['estado'] for i in r['itens']}
    exigir(
        recibo['saida']
        == (
            1
            if 'FALHA' in status
            else 3
            if 'PENDENTE' in status
            else 0
        ),
        'Código divergente.',
    )


def publicar(p, pasta, b, raiz=ROOT):
    digest = sha(b)
    nonce = receber(p)['pronto']
    exigir(re.fullmatch('[0-9a-f]{32}', nonce), 'Sessão inválida.')
    tmp = pasta / ('.retrodata-' + nonce + '.tmp') if pasta else None
    criada = False
    ok = False
    try:
        if tmp:
            try:
                with tmp.open('xb') as f:
                    criada = True
                    f.write(b)
                ok = True
            except OSError:
                print('SHARE indisponível. Tentando pelo SSH.')
        enviar(p, sha=digest, share=ok)
        resposta = receber(p)
        if resposta.get('enviar'):
            enviar(p, pacote=base64.b64encode(b).decode())
            resposta = receber(p)
        via = resposta['instalando']
        exigir(via in ('SSH', 'SHARE'), 'Canal inválido.')
    finally:
        if criada:
            try:
                if (
                    tmp.is_file()
                    and not tmp.is_symlink()
                    and tmp.stat().st_size <= len(b)
                    and b.startswith(tmp.read_bytes())
                ):
                    tmp.unlink()
            except OSError:
                print('Arquivo temporário no SHARE não removido.')
    print(
        'Transferência por',
        via,
        '. Instalando e homologando. Aguarde.',
        flush=True,
    )
    recibo = receber(p)
    log = None
    if pasta and ok:
        try:
            share = pc.ler(pasta / 'logs/retrodata/diagnostico.json')[
                0
            ]
            if sha(share) == recibo['log']:
                log = share
        except (
            OSError,
            ValueError,
            TypeError,
            KeyError,
            AttributeError,
            RecursionError,
        ):
            pass
    enviar(p, recuperar=log is None)
    if log is None:
        log = base64.b64decode(receber(p)['dados'], validate=True)
        print('Log recuperado por SSH.')
    conferir(log, recibo, digest)
    local, doc = pc.guardar(log, raiz)
    print('Serviço habilitado. Log validado em', local)
    if re.fullmatch('[a-f0-9]{32}', str(recibo.get('reserva'))):
        print('Reserva da instalação', recibo['reserva'])
    for item in doc['ultima']['itens']:
        if item['estado'] != 'OK':
            print(item['estado'], item['codigo'])
    return recibo['saida']


def executar(args):
    cmd = argumentos(args.host, args.interativo)
    pasta = None if args.somente_ssh else destino(args.host)
    b = arcade.distribuir(ROOT)
    exigir(0 < len(b) <= 1 << 20, 'Pacote excede o limite.')
    codigo = filho(ROOT, 'scripts/alvo_44.py').read_bytes()
    print('Conectando a', args.host, flush=True)
    with subprocess.Popen(
        cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as p:
        prazo = threading.Timer(7200, p.kill)
        prazo.start()
        try:
            p.stdin.write(base64.b64encode(codigo) + b'\n')
            p.stdin.flush()
            rc = publicar(p, pasta, b)
            exigir(p.wait(timeout=30) == 0, 'SSH terminou com erro.')
            return rc
        finally:
            prazo.cancel()
            if p.poll() is None:
                p.kill()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--host', default='BATOCERA')
    cli.add_argument(
        '--interativo',
        action='store_true',
        help='Permite confirmação e senha no cliente SSH do Windows.',
    )
    cli.add_argument('--somente-ssh', action='store_true')
    args = cli.parse_args()
    try:
        return executar(args)
    except ValueError as e:
        print(
            str(e)[:180]
            if type(e) is ValueError
            else 'Resposta inválida.'
        )
    except (
        KeyError,
        AttributeError,
        TypeError,
        RecursionError,
        OSError,
        subprocess.SubprocessError,
    ) as e:
        print('Falha na implantação.', type(e).__name__)
    print('Sem confirmação completa. Confira a conexão e repita.')
    return 2


if __name__ == '__main__':
    sys.exit(main())

<!-- JeanCarloEM · https://github.com/jcempro/retrodata · MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso e distribuição sob os termos da licença, sem garantia. Referência RCF.md. -->
# FT-002 · Acionamento do Windows no Batocera 44

A [solicitação](adendo-09.md) parte de `e5cad8469c` em `dev`. O acervo contém arquivos regulares `.pc`, com uma chamada Bash a `windows.launcher.sh` por título. O catálogo sozinho não instalava a associação no frontend. A raiz de usuário não continha comando personalizado de Windows. Não havia um aparelho executando a versão 44 disponível para homologação nesta sessão.

## O que a versão 44 executa

1. A [definição de extensões](https://github.com/batocera-linux/batocera.linux/blob/44/package/batocera/wine/wine-tkg/wine-tkg.wine.core.yml) inclui `pc`. O [gerador do comando](https://github.com/batocera-linux/batocera.linux/blob/44/python-src/batocera-es-system/batocera_es_system/es_systems.py#L49-L50) envia o caminho a `batocera-launch`.
2. O [gerador Wine](https://github.com/batocera-linux/batocera.linux/blob/44/python-src/batocera-launch/batocera_launch/emulators/wine.py#L49-L75) delega a `batocera-wine windows play`. Na [seleção por extensão](https://github.com/batocera-linux/batocera.linux/blob/44/package/batocera/wine/batocera-wine/batocera-wine#L1285-L1297), `pc` conduz a [play_pc](https://github.com/batocera-linux/batocera.linux/blob/44/package/batocera/wine/batocera-wine/batocera-wine#L850-L879), que trabalha com diretório, `autorun.cmd` e prefixo. Esse caminho não interpreta um script Bash.
3. A [revisão do frontend usada no build](https://github.com/batocera-linux/batocera.linux/blob/44/package/batocera/emulationstation/batocera-emulationstation/batocera-emulationstation.mk#L7-L9) aceita [complementos parciais por nome de sistema](https://github.com/batocera-linux/batocera-emulationstation/blob/04b2a9e6cee66e1b89434b8a2cfa23d952875e53/es-app/src/SystemData.cpp#L807-L875) e [escapa o caminho de ROM antes da substituição](https://github.com/batocera-linux/batocera-emulationstation/blob/04b2a9e6cee66e1b89434b8a2cfa23d952875e53/es-app/src/FileData.cpp#L568-L600).
4. A [seleção explícita de emulador](https://github.com/batocera-linux/batocera.linux/blob/44/python-src/batocera-launch/batocera_launch/config/config.py#L270-L296) permite chamar o [emulador sh](https://github.com/batocera-linux/batocera.linux/blob/44/python-src/batocera-launch/batocera_launch/emulators/sh.py) para o arquivo selecionado. O plugin ativa configuração SDL e usa o Bash. Isso conserva o launcher do sistema, mas o tratamento de teclas de saída e as opções específicas do gerador Wine são diferentes.
5. O [layout oficial de Wine](https://github.com/batocera-linux/batocera.linux/blob/44/package/batocera/wine/batocera-wine/batocera-wine#L1185-L1263) admite binários fora do `PATH`. A resolução local consulta a preferência configurada, trata as variantes de diretório e preserva o nome de prefixo já usado pelo projeto.

## Intervenção e provas

O [comando complementar](../../../../system/configs/emulationstation/es_systems_retrodata.cfg) substitui apenas a chamada de Windows. O [despachante](../../../../system/configs/emulationstation/retrodata_windows.py) valida o modelo e a posição do arquivo. Somente arquivos regulares elegíveis recebem a seleção explícita de `sh`. A ponte mantém pastas `.pc` e outros formatos nativos na rota anterior e recusa EXEs internos em pastas gerenciadas. A varredura original do frontend continua podendo exibir EXEs internos. A lista de extensões foi preservada para não ocultar jogos nativos.

A mudança de código está em `a84a9df5c2`. Nenhum arquivo `.pc`, EXE, catálogo, mapa de integridade, BIOS ou save precisou mudar. A versão anterior do launcher permanece no Git e em `.retrodata-local/ft002-batocera44/`. O controle de integridade por JSON continua separado do acionamento.

| Prova | Resultado |
| --- | --- |
| Suíte Python, PowerShell e Bash com [testes da integração](../../../../tests/test_windows_44.py) | 34 testes aprovados |
| Conferência do catálogo local | 22 estruturas válidas, uma entrada suspensa |
| Exercício dos 22 encaminhadores em cópia com destinos vazios e Wine simulado | Diretório, executável, prefixo, marcador de rota e estado de sucesso corretos em 22 casos |
| Entrada 81459 | Bloqueada antes de abrir o executável sinalizado pelo Windows |
| Imagem artificial do aparelho | Versão 44 reconhecida, ausência de Wine e conflitos de comando ou extensão detectados |
| Efeitos sobre o sistema instalado | Nenhuma edição de `/usr`, de imagem do Batocera ou de dispositivo externo |

O exercício não executou jogos reais, o EmulationStation, o Wine da instalação ou o próprio `batocera-launch`. A linha de comando foi interceptada nos testes, e o passo do emulador `sh` foi reproduzido com o Bash do Git. O resultado comprova a integração na árvore de usuário em teste. O aceite S03/S07 depende de [ativação, teste funcional e eventual reversão no aparelho](../../../../MANUTENCAO.md#ativação-no-batocera-44).

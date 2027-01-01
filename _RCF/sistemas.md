<!-- JeanCarloEM · https://github.com/jcempro/retrodata · MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso e distribuição sob os termos da licença, sem garantia. Referência RCF.md. -->
# Sistemas, emuladores e BIOS

## Perfil do alvo

**S01.** Antes de alterar formatos ou opções, o perfil DEVE identificar versão do Batocera, arquitetura, dispositivo gráfico, sistema, emulador, núcleo, versão do conjunto quando aplicável e recursos do tema. A versão da governança, o canal de atualização e os arquivos presentes NÃO DEVEM servir como versão do Batocera. [PENDENTE-CODIGO]

**S02.** A [configuração de usuário](https://www.wiki.batocera.org/batocera_conf_syntax) DEVE residir em `system/batocera.conf`. Conferir a opção reconhecida na versão alvo e, onde a chave admitir, a especialização global → sistema → jogo. A sessão de teste DEVE registrar o valor efetivo e eventuais opções transitórias de execução sem persistir ajustes de teste. Preservar comentários, chaves não relacionadas e preferências do usuário. Verificar duplicidade, suporte do núcleo e persistência após reinício. [PENDENTE-CODIGO]

**S03.** Uma mudança de emulador DEVE conservar saves, controles, proporção, idioma, áudio e saída para o menu. Verificar antes e depois o início de um jogo, entrada pelo controle, som, imagem, gravação e retomada em perfil descartável. Falha, núcleo indisponível ou opção ignorada DEVE bloquear a promoção do ajuste e restaurar a configuração anterior. [PENDENTE-CODIGO]

## Sistemas do acervo

| Sistema | Evidência de identificação | Teste decisivo |
| --- | --- | --- |
| `megadrive`, `n64`, `nes`, `snes`, `atari2600` | Pasta de sistema e formato interno do cartucho, inclusive em contêiner | Núcleo aceita extensão externa e membro interno. Verificar região, revisão e tradução |
| `fbneo` | Versão do núcleo, DAT, nome curto e composição do conjunto | Arquivo reconhecido, pais, clones, dispositivos e BIOS disponíveis |
| `psx` | Disco simples ou conjunto, índice, pistas, região e BIOS | Leitura e troca de disco quando aplicável |
| `ps2` | Seleção de PCSX2, imagem e firmware compatíveis | Inicialização no dispositivo e região previstos |
| `windows` | Método de lançamento, executável, prefixo e dependências | Inicialização pelo menu, persistência e encerramento sem afetar outro prefixo |

**S04.** Para cartuchos e novos sistemas, a entrada DEVE corresponder ao diretório e às extensões declaradas no alvo. Conferir membros do arquivo compactado e distinguir suporte, variante, tradução e jogo independente. Arquivo selecionável sem entrada, inclusive duas representações da mesma obra, DEVE ser classificado sem descarte automático. [PENDENTE-CODIGO]

**S05.** [Arcade](https://wiki.batocera.org/arcade) e [FBNeo](https://wiki.batocera.org/systems:fbneo) DEVEM manter nomes curtos exigidos pelo DAT do núcleo, com o título legível no XML. Bloquear normalização genérica de ROMs de arcade. Validar formato real, nomes, tamanhos e checksums internos, modo merged, split ou não mesclado, relações com pais e BIOS. Coincidência parcial, sufixo de ID ou extensão renomeada NÃO DEVE justificar uma conversão. Arquivos de suporte exigidos, como `neogeo.zip` quando aplicável, dependem do local de busca efetivo do núcleo. [PENDENTE-CODIGO]

**S06.** Para [PSX](https://wiki.batocera.org/systems:psx) e [PS2](https://wiki.batocera.org/systems:ps2), o conjunto DEVE preservar ordenação de discos, arquivos de índice e referências a pistas. Em CUE/BIN, verificar cada nome e faixa. Em M3U, cada caminho e sua ordem. Para CHD ou PBP, conferir formato, integridade e suporte do emulador selecionado. Um pacote `.7z` de PSX DEVE ficar sob revisão até comprovar suporte ou preparar uma derivação autorizada. [PENDENTE-CODIGO]

**S07.** Para [Windows](https://wiki.batocera.org/systems:windows), o método padrão de pasta `<jogo>.pc` com `autorun.cmd` e `CMD=` apontando ao executável DEVE ser distinguido de um arquivo Bash com o mesmo sufixo. Integração personalizada exige prova do despachante no alvo, LF, sintaxe válida, caminhos independentes do diretório corrente e argumentos com espaços preservados. Cada jogo DEVE usar prefixo próprio e dependências explícitas. Não executar automaticamente instaladores, arquivos de registro ou comandos locais sem procedência e efeito validados. [PENDENTE-CODIGO]

## Identificação de BIOS

**S08.** O diagnóstico DEVE cruzar [verificação de BIOS do Batocera](https://wiki.batocera.org/add_games_bios), requisitos do núcleo e arquivos existentes. Registrar por requisito sistema, versão, região, obrigatoriedade ou grupo de alternativas, caminho e caixa exatos, algoritmo, referência e valor obtido. MD5 documentado identifica a versão esperada. SHA-256 local controla preservação. Um NÃO DEVE substituir o outro. [PENDENTE-CODIGO]

**S09.** O resultado DEVE discriminar compatível, alternativa aceita, opcional ausente, obrigatório ausente, local divergente, conteúdo divergente ou inconclusivo. Por exemplo, no Batocera 39 o caminho verificado para PS2 é `bios/ps2/ps2-0230a-20080220.bin`. A regra das versões até 38 usa outros caminhos. NVM e MEC, configuração de máquina, bases DAT, patches e arte NÃO DEVEM ser confundidos com o firmware. [PENDENTE-CODIGO]

**S10.** A regularização DEVE aproveitar material legítimo disponível, preservar alternativas e dados mutáveis e repetir a verificação no alvo após ajuste de associação ou localização. Nome igual com bytes distintos, mesma imagem em locais diferentes e ausência de referência confiável DEVEM gerar diagnóstico individual. Nenhuma dessas situações autoriza editar, baixar ou distribuir firmware. [PENDENTE-CODIGO]

## Windows · acionamento local pelo windows.launcher.sh

Este perfil descreve a integração mantida aqui. Os encaminhadores e o [launcher Bash](../roms/windows/windows.launcher.sh) estão versionados desde `02918d8450`. A data de inclusão no Git não comprova autoria original ou instalação do despachante no aparelho. A [documentação do Batocera](https://wiki.batocera.org/systems%3Awindows) também descreve o método de diretório `Nome.pc/autorun.cmd`, em que `DIR=` e `CMD=` são instruções próprias. O perfil local tem um **arquivo Bash** terminado em `.pc`. A extensão sozinha não escolhe um interpretador nem instala a integração.

### Do catálogo até o processo

```text
roms/windows/
  gamelist.xml
  windows.launcher.sh
  Shank 2 (USA)/
    Shank 2 [337076].pc
    bin/Shank2.exe
    Shank 2 (USA).sha256.json
```

O vínculo real vem de `/gameList/game/path` em [gamelist.xml](../roms/windows/gamelist.xml). O ID é opcional no nome. Nunca derivar o nome do EXE pelo título, pelo ID ou pelo arquivo JSON.

**W01.** No perfil Bash, o despachante do frontend DEVE resolver o caminho relativo ao sistema e chamar o arquivo regular `.pc` via Bash ou execução direta com permissão apropriada. O arquivo DEVE estar um nível abaixo de `roms/windows`, em UTF-8 sem BOM e LF. O encaminhador DEVE resolver a pasta pelo próprio caminho físico, chamar o launcher do nível superior com um EXE relativo explícito no jogo e preservar os argumentos, inclusive os vazios. Um destino relativo ausente NÃO DEVE resolver contra a pasta de trabalho do frontend. [69fb154]

Corpo mínimo do encaminhador, omitidos apenas os comentários de identificação.

```bash
#!/bin/bash
set -eu
dir="$(cd -- "$(dirname -- "$0")" && pwd -P)"
exec "$dir/../windows.launcher.sh" "$dir" "bin/Shank2.exe" "$@"
```

Sintaxe do launcher para chamada direta em uma instalação configurada e confiável.

```text
windows.launcher.sh GAME_DIR [EXECUTAVEL [ARGUMENTO ...]]
```

| Entrada | Interpretação observada |
| --- | --- |
| `$1` | Pasta existente do jogo. Seu nome final identifica o prefixo e o log pertence à pasta |
| `$2` | Executável relativo à pasta ou absoluto em uso manual. Quando omitido ou vazio, consulta `GAME_EXE` e em seguida tenta o primeiro EXE elegível em ordem de classificação, excluindo nomes iniciados por `unins`, `setup` e `install`. A heurística não identifica a edição com segurança |
| `$3` em diante | Argumentos individuais guardados em `GAME_ARGS` e entregues a `"$RUNNER" "$EXE_NAME" "${GAME_ARGS[@]}"` a partir da pasta do EXE |
| Ambiente | `RUNNER` identifica um comando, com resolução conforme o ambiente descrito em W03. `WINEARCH` assume `win64`. `ENGINE` e `WINETRICKS_PACKAGES` podem especializar a seleção automática |

O prefixo é `/userdata/saves/windows/<pasta do jogo>`. A alteração do nome da pasta muda a associação de saves e exige planejamento específico. A inicialização procura `system.reg` e chama `wineboot -u` se faltar. `.engine` guarda a detecção, `.deps.hash` e `.reg_*.hash` controlam operações opcionais. O cache do Winetricks fica em `/userdata/system/winecache/winetricks`. A tentativa normal precede a tentativa com DXVK desabilitado e a de renderização por software. `launch.log` registra as tentativas, com rotação em `launch.log.old`. `.state` guarda `status=ok` ou `status=fail` após as tentativas. Em falha anterior às tentativas, o estado antigo às vezes permanece. Sucesso do processo não comprova jogabilidade.

Os controles `RETRODATA_ALLOW_CONFIG=1`, `RETRODATA_ALLOW_REG=1` e `RETRODATA_ALLOW_DEPS=1` habilitam respectivamente a execução de `config.sh` na shell, a importação de `install*.reg` e a instalação opcional de dependências. Sem autorização específica, todos ficam inativos. O script particular `launch.sh` de Broforce não integra essa cadeia.

### JSON de integridade e diagnóstico

**W02.** O arquivo `.sha256.json` DEVE permanecer um inventário de integridade conforme [F07](ferramentas.md), separado do protocolo de lançamento. O launcher NÃO DEVE executar nem interpretar o JSON como parâmetros, comandos, EXE ou autorização. A conferência mínima DEVE validar a folha do `.pc` e a do EXE, incluindo subpastas. A coexistência dos dois locais de manifesto, chaves conflitantes, leitura bloqueada ou hash divergente DEVE impedir inicialização automática do mapa afetado. Uma exclusão explícita da leitura DEVE aparecer como pendência. [69fb154]

O local legado é `<pasta>/<pasta>.sha256.json`. O adjacente é `<pasta>.sha256.json` junto à pasta. O [verificador](../scripts/windows_pc.py) aceita um único mapa, usa o que já existe e só inicializa um objeto vazio mediante opção explícita. O mapa representa os nomes relativos à pasta, com um objeto por subdiretório e uma string de 64 dígitos hexadecimais por arquivo. Exemplo de estrutura com valores ilustrativos.

```json
{
  "Jogo.pc": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
  "bin": {
    "Jogo.exe": "abcdef0123456789abcdef0123456789abcdef0123456789abcdef0123456789"
  }
}
```

O escopo mínimo não equivale à verificação integral de DLLs, saves ou recursos. `brs.json` é índice nominal. O controle adjacente `.pc.sha256` e os marcadores de cache do Wine também têm funções distintas. Ausência ou vazio de JSON não impede tecnicamente o Bash de iniciar. A aprovação de integridade continua pendente nesses casos.

Para homologar no aparelho, identificar a configuração que associa o sufixo ao Bash, conferir a montagem e as permissões, provar a passagem dos argumentos e testar um jogo confiável com prefixo isolado. Se o frontend tratar o arquivo como pasta ou não delegar ao Bash, registrar incompatibilidade e preservar o perfil existente.

### Integração do EmulationStation 44

**W03.** A [sobreposição de usuário](../system/configs/emulationstation/es_systems_retrodata.cfg) DEVE especializar apenas o comando do sistema `windows`. O [despachante](../system/configs/emulationstation/retrodata_windows.py) DEVE entregar ao `batocera-launch` o sistema, o jogo, os controles e os metadados do frontend. Para arquivo `.pc` regular, exigir entrada única catalogada, modelo Bash local válido, destino interno existente e launcher executável. Selecionar `-emulator sh -core sh` somente nessa rota. Encaminhar diretórios `.pc` e demais formatos nativos pela seleção original. Impedir o lançamento direto dos EXEs internos de pastas gerenciadas, de entradas suspensas e de arquivos Bash fora do contrato. [6731971]

A [geração oficial do comando](https://github.com/batocera-linux/batocera.linux/blob/44/python-src/batocera-es-system/batocera_es_system/es_systems.py#L50) usa `%ROM%` já escapado pelo frontend. O primeiro argumento do despachante contém esse caminho. Opções de emulação permanecem no frontend. O [emulador sh](https://github.com/batocera-linux/batocera.linux/blob/44/python-src/batocera-launch/batocera_launch/emulators/sh.py) entrega ao Bash o arquivo escolhido, sem passar os parâmetros de controles ao EXE. A passagem de argumentos adicionais descrita em W01 vale quando o chamador os fornece diretamente ao `.pc`.

O launcher respeita `RUNNER` explícito. No layout da versão 44, consulta `wine-runner` e depois `core` por jogo, sistema e configuração global. Reconhece Wine TKG, Proton e a pasta personalizada selecionada. O padrão em `/usr/wine` é `wine-tkg`. A ausência dessa raiz permite a busca de `wine` no ambiente. O [guia de operação](../MANUTENCAO.md) descreve a conferência no aparelho e a reversão. A ponte não importa automaticamente presets gráficos ou instaladores do fluxo nativo de Wine.

**W04.** A homologação local no Batocera 44 DEVE verificar offline a instalação e a rota Windows, a estrutura e a integridade do encaminhador e do destino, o runner, o prefixo e as evidências da última sessão. Distinguir falha, suspensão e falta de evidência. Preservar originais e suspensões, sem iniciar jogo, Wine ou instaladores. Emitir diagnóstico por jogo com orientação em JSON e texto em pasta exclusiva de logs ou somente JSON na saída padrão. A aprovação automática não comprova a experiência funcional. [9b02fda]

## Perfil de TV e rotas de arcade · FT-002, adendo 11

**V01.** Para Intel integrado x86_64 no Batocera 44, o perfil DEVE limitar a saída a 1080p nas TVs Full HD e UHD, ajustar a imagem proporcionalmente sem moldura nem escala inteira e separar a resolução nativa do PCSX2 da saída. Conferir modo negociado, persistência e conflitos locais sem forçar a proporção do jogo. Preferir xBRZ leve em consoles 2D e Anime4K em seleção ilustrada, com recuo por indisponibilidade ou perda de fluidez. Preservar controles, saves, originais e ajustes alheios. O ajuste no alvo DEVE permitir simulação, repetição e reversão. [5c97a35]

**A01.** A associação de arcade DEVE preferir FBNeo e admitir alternativas da versão 44 identificadas por DAT fixado. Exigir composição completa unívoca, CRC testado, dependências atendidas e vínculo ao arquivo por SHA-256. Fornecer nome curto ao núcleo durante a sessão sem renomear o original, reescrever metadados nem manter cópia de jogo. Falha ou ausência de prova DEVE manter a rota nativa ou produzir diagnóstico, sem promover resultado parcial a jogo homologado. [5c97a35]

**A02.** Para o saldo do adendo 12, a composição temporária DEVE aceitar somente chips provenientes de arquivos locais identificados por SHA-256, validados por tamanho, CRC e hashes disponíveis do DAT. Admitir reorganização de planos gráficos MVS, leitura do ZIP interno, remoção de diretórios e composição entre fontes quando houver prova integral de identidade. Em coleção mesclada, o nome curto exato só desempata variantes completas. Nenhum dado ausente DEVE ser inventado. Manter uma única receita por origem e usar espaço temporário limitado, com recusa de caminhos externos, conflitos e alterações. Preservar rotas anteriores, diagnosticar casos residuais e testar a reprodução sem alteração de originais. [7b6e250]

**A03.** Para o saldo de 255, aplicar A01 e A02 também aos ZIPs internos de variante e pai CP2, sob limites cumulativos. Componentes transformados exigem correspondência integral com a referência do núcleo. A validação DEVE cobrir o pacote vigente, preservar opções anteriores e separar rotas padrão, condicionais e pendências por origem. [PENDENTE-CODIGO]

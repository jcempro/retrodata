<!-- JeanCarloEM · https://github.com/jcempro/retrodata · MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso e distribuição sob os termos da licença, sem garantia. Referência RCF.md. -->
# Manutenção do acervo

Use Python 3.12 ou posterior, Git e PowerShell 7 na raiz. Os testes usam a biblioteca padrão do Python e o executável `pwsh`. Feche o EmulationStation, scrapers e sincronizadores antes de aplicar alterações. Mantenha uma cópia externa do acervo. As reservas locais permitem desfazer trocas, mas compartilham o volume de origem.

## Rotina offline

```powershell
python -B -X utf8 scripts/acervo.py --completar --midias --relatorio
python -B -X utf8 scripts/verificar_44.py
python -B -X utf8 -m unittest discover -s tests
```

O primeiro comando calcula o plano. `--relatorio` grava o detalhe em `.retrodata-local/relatorio-*.json`, mesmo em simulação. Sem essa opção, a simulação só imprime o resumo. `--sistema nes` restringe o lote e pode ser repetido. Por padrão entram as pastas com `gamelist.xml`. O segundo comando usa o [perfil do Batocera 44](config/bios-44.json) e retorna 3 quando há pendências. Acrescente `--detalhes` para ver caminhos. O verificador cobre os nove arquivos do perfil, assinaturas iniciais e destinos dos lançadores locais. A homologação dos emuladores é separada.

Para efetivar um plano revisado, repita as mesmas opções com `--aplicar`. O programa recalcula o lote. O exemplo abaixo restringe o lote a um sistema.

```powershell
python -B -X utf8 scripts/acervo.py --sistema nes --completar --midias --aplicar
python -B -X utf8 scripts/acervo.py --sistema nes --completar --midias
```

Confira o resultado esperado `Alterações previstas 0` e leia também os eventos de revisão. Sem alterações ainda pode haver dúvidas. Os scripts não solicitam credenciais, contexto de conversa, modelos ou serviços pagos.

## De onde vêm os dados

- Datas completas do XML passam pela validação do calendário. A conversão de `AAAA/MM/DD` mantém dia, mês e ano. Uma sentinela fica pendente se não houver evidência suficiente. Conteúdos estruturados e CDATA são preservados.
- `--completar` cruza o TXT local com sistema, caminho, título e ID disponível. Só insere elementos ausentes de desenvolvedor, editora, gênero e jogadores. Campos existentes continuam com o valor original. O CSV GameStick e o TXT seguem os arquivos encontrados e associações inequívocas. O histórico `*_export.csv` não é regenerado.
- Para uma data externa, associe em [fontes.json](config/fontes.json) o sistema, o ID local, o título exato e a URL `https://store.steampowered.com/app/APPID/`. Omita `data` até a primeira consulta. Um ID do catálogo não equivale ao AppID da loja. A consulta envia apenas o AppID e parâmetros públicos. Não há busca por semelhança.
- Execute `python -B -X utf8 scripts/acervo.py --sistema windows --consultar-steam`. Somente registros sem data geram consulta. Confira o resultado e acrescente `--aplicar` para guardar a evidência e atualizar fichas elegíveis no mesmo lote. Falha de rede ou data incompleta interrompe a aquisição. `python -B -X utf8 scripts/consultar_steam.py` reconfere pela rede as datas registradas. O acervo permanece utilizável sem conexão.
- Casos ambíguos ficam no relatório. Um revisor local pode avaliar só os casos pendentes. O programa não envia arquivos a um modelo nem usa sugestões de texto como prova.

## Impedir e corrigir duplicatas

Antes de importar, direcione os arquivos para `.retrodata-local/entrada/nes/media/`, incluindo as subpastas desejadas. Execute `python -B -X utf8 scripts/entrada.py --sistema nes` antes da cópia. A saída contém um objeto JSON por mídia reconhecida. O código 3 bloqueia a importação automática do lote pelo chamador. O código 1 indica erro. O código 0 indica apenas que os itens reconhecidos passaram pela comparação. O comando não copia nem modifica arquivos. Um scraper externo precisa chamar essa etapa para se beneficiar dela.

| Resultado | Ação |
| --- | --- |
| `reutilizar` | Associar o campo correspondente ao caminho ativo devolvido |
| `repetido-na-entrada` | Processar uma única vez os bytes recebidos em subpastas diferentes |
| `revisar-historico` | Conferir os consumidores da cópia já existente |
| `colisao-de-nome` ou `revisar-formato` | Reter a entrada até esclarecer o conflito |
| `novo` | Conferir jogo, papel, formato, procedência e destino antes da importação |

No catálogo, `--midias` agrupa por tamanho e confere SHA-256 integral. A unidade é o sistema. Um caminho pode atender vários jogos e papéis, inclusive `mix` e `extra1`. Entre caminhos ativos de mesmo conteúdo e extensão coerente, a ferramenta prioriza disponibilidade no Git, sufixo de hash, quantidade de referências, comprimento e ordem lexical. O sufixo sozinho nunca decide equivalência. Um campo compartilhado mantém sua função. Imagens visualmente parecidas, recortes e conversões não são fundidos.

- `--inventario` inclui arquivos sem vínculo. `--formatos` permite criar uma cópia com extensão de acordo com a assinatura PNG/JPEG, sem transcodificação. Verifique a decodificação. O original permanece.
- `--recolher` inclui o inventário e propõe reserva somente para cópias com sobrevivente ativo. Protege rastreados, nomes com sufixo de hash correspondente, controles adjacentes e referências detectadas no XML final, em arquivos auxiliares do sistema e nas coleções. Verifique também usos implícitos por temas ou ferramentas externas. Não há descarte automático.
- A transação grava `plano.json`, originais de textos e cópias recolhidas em `.retrodata-local/<lote>/`. Cada movimento revalida origem e sobrevivente. Falhas durante a troca acionam reversão. O marcador `concluido` indica sucesso. Se restar `em-aplicacao`, confira processo, plano, arquivos e hashes antes de liberar outra execução.
- Para reversão manual, suspenda gravações, confira os hashes finais e reverta os lotes do mais recente ao mais antigo. Reponha primeiro as reservas nos caminhos livres originais, depois os textos a partir do lote. Preserve as cópias de extensão ajustada até confirmar ausência de consumidores. Nunca sobrescreva uma edição posterior.

## Ferramentas auxiliares

Dentro de `roms/`, use `./bindBRs.ps1 -VerifyOnly` para conferir o índice e `./NormalizaNomesROMs.ps1 -VerifyOnly -Sistemas nes` para conferência de cartuchos. O primeiro script sem a opção pode gravar o índice e recusa perda de títulos. O segundo simula por padrão. Restrinja `-Fix -Sistemas nes` a uma cópia de ensaio. O fluxo de nomes só trata cartuchos diretos de NES, SNES, Mega Drive e N64. Uma troca pode exigir atualização de saves, coleções e derivados. `-Midias` encaminha ao fluxo Python separadamente.

Os lançadores Bash de Windows precisam do despachante instalado no alvo. Configuração executável, importação de registro e instalação de dependências ficam desativadas por padrão. Só habilite `RETRODATA_ALLOW_CONFIG=1`, `RETRODATA_ALLOW_REG=1` ou `RETRODATA_ALLOW_DEPS=1` depois de conferir o material e o prefixo. Não execute jogos de terceiros para testar o repositório.

Consulte o [RCF](RCF.md) e a [validação da FT-002](.ia.rules/state/requests/FT-002/validacao.md).

## Ativação no Batocera 44

A árvore do projeto representa o conteúdo de `/userdata`. O [complemento de sistema](system/configs/emulationstation/es_systems_retrodata.cfg) troca apenas o comando de `windows` e usa o [despachante](system/configs/emulationstation/retrodata_windows.py). Não substitua `/usr/share/emulationstation/es_systems.cfg`. Se existir outro comando personalizado para Windows, compare as configurações antes de ativar a ponte.

1. Com o frontend parado, preserve uma cópia de quaisquer arquivos homônimos no aparelho. Sincronize primeiro `roms/windows/windows.launcher.sh`, os arquivos `.pc` do catálogo, `gamelist.xml`, os mapas de integridade existentes e os dois scripts `retrodata_windows.py` e `homologar_windows.py` de `system/configs/emulationstation/` nos caminhos correspondentes de `/userdata`. Preserve os jogos e saves. O arquivo Bash compartilhado precisa ser executável na montagem. O Git já registra o modo `100755`. Se a montagem for `noexec`, o diagnóstico recusará a ativação.
2. Coloque `system/configs/emulationstation/es_systems_retrodata.cfg` no mesmo diretório do despachante por último. Uma sincronização que leve apenas a pasta `roms` não instala o complemento.
3. No aparelho, faça a [homologação automatizada](#homologação-automatizada-do-windows-no-batocera-44) para conferir a revisão antes de usar o launcher. A conferência breve abaixo também está disponível para instalações já validadas. Ela não inicia jogos, não cria prefixos e não carrega `config.sh`.

```sh
/usr/bin/python3 -I -B /userdata/system/configs/emulationstation/retrodata_windows.py --verificar
```

O diagnóstico verifica versão, configuração de Windows, presença do comando nativo e do emulador `sh`, modelo de cada arquivo e resolução do Wine. Código 0 indica verificações locais aprovadas. Código 3 indica entradas pendentes. O ID 81459 continua suspenso por segurança. Código 1 indica erro de instalação ou configuração. As definições nativas de pasta e de extensão são preservadas. Se a varredura também mostrar EXEs internos, escolha o `.pc`. A ponte recusa esses EXEs em pastas gerenciadas para não contornar o encaminhador.

4. Reinicie o EmulationStation para recarregar a configuração. Em perfil de teste, abra pelo menu um jogo confiável já validado. Confira `launch.log` na pasta do título. A sessão nova deve registrar `[ROTA]`, `[WINE]` e `[RUN]`. Compare horários para não confundir o resultado com o de uma sessão antiga. Confira imagem, áudio, controle, saída para o menu e retomada do save em perfil separado. A configuração de controle é enviada ao `batocera-launch`. O emulador `sh` usa seu próprio tratamento de saída e não reproduz todas as opções do gerador Wine.
5. Se houver regressão, retire somente `es_systems_retrodata.cfg` do conjunto de arquivos com extensão `.cfg`, restaure os arquivos anteriores que foram trocados e reinicie o frontend. O comando padrão volta a reger Windows. O retorno ao padrão não interpreta os arquivos Bash como pastas de jogo.

[Relatório de integração e fontes da versão 44](.ia.rules/state/requests/FT-002/windows-44.md)

## Homologação automatizada do Windows no Batocera 44

Use o [diagnóstico](system/configs/emulationstation/homologar_windows.py) no terminal do aparelho, com o jogo fechado, após sincronizar a [integração](#ativação-no-batocera-44). É possível repetir a análise depois de uma sessão de teste pelo menu. O programa funciona offline com o Python da imagem. Não instala pacotes nem inicia o EmulationStation, o Wine ou os jogos.

```sh
/usr/bin/python3 -I -B /userdata/system/configs/emulationstation/homologar_windows.py
```

O terminal mostra o resultado e uma nova pasta em `/userdata/system/logs/retrodata-windows/`. Abra `diagnostico.txt` para localizar cada falha e a ação recomendada. Para automação, leia `diagnostico.json` ou acrescente `--stdout` ao comando para obter somente o JSON, sem gravar relatórios. O JSON inclui a instalação, os testes por jogo, os totais por estado e o código de saída. Em falha de publicação o JSON vai ao terminal e a mensagem de erro segue pela saída de erro. Pastas `.parcial-*` não são relatórios concluídos.

| Saída | Como interpretar |
| --- | --- |
| 0 | A instalação e as verificações automáticas passaram. O histórico é evidência indireta. |
| 1 | Houve falha técnica ou de gravação. Confira primeiro `sistema` e depois `jogos`. |
| 3 | Há suspensão ou evidência pendente, sem outra falha. O ID 81459 permanece bloqueado, inclusive para leitura do EXE. |
| 2 | O comando recebeu uma opção inválida. |

O script confere os arquivos de configuração em disco, o plugin `sh` e o launcher antes de consultar o runner com `--verificar`. Não carrega `config.sh`, não importa registros e não executa o Winetricks. A presença dos opcionais é informativa. Para cada arquivo local `.pc`, confere o destino e as duas folhas do [mapa SHA-256](_RCF/sistemas.md). Preserve o mapa previamente validado ao sincronizar a pasta. Um mapa ausente ou divergente exige conferência com a origem. Diretórios `.pc` nativos ficam identificados à parte.

A análise da sessão usa os marcadores nos últimos 128 KiB de `launch.log` e a data e o conteúdo de `.state`. Um prefixo ainda ausente é compatível com o primeiro uso. Sem evidência de sessão pelo menu, o histórico fica pendente. O log não é copiado. Os relatórios incluem nomes de jogos e caminhos locais. Confira esses dados antes de compartilhá-los.

Distribua o diagnóstico, o despachante e o launcher da mesma revisão. Para mudar qualquer um dos dois componentes conferidos, revise o novo código e os testes antes de atualizar os SHA-256 fixados no diagnóstico. O hash do Python normaliza CRLF para LF. O Bash exige LF no arquivo original. O teste funcional de imagem, som, controles, saída e saves continua separado.

## Verificar Windows sem iniciar jogos

O [contrato do Windows](_RCF/sistemas.md) contém o caminho exato, o exemplo de `.pc` e o formato do JSON. Execute `python -B -X utf8 scripts/windows_pc.py --detalhes --excluir-id 81459` para verificar o perfil desta instalação sem ler o executável sinalizado pelo Windows. O código 3 indica pendência. O número é o ID local do jogo, distinto do AppID. O parâmetro `--excluir-id` é repetível.

`--iniciar-vazios` escreve apenas nos mapas vazios existentes, com backup. São conferidos o encaminhador e o executável de destino. Uma divergência não é sobrescrita. Verificar o mapa não inicia o launcher. A montagem do dispositivo precisa permitir execução do launcher e manter as permissões ou o equivalente no sistema alvo. O teste de encaminhamento utiliza Bash e um Wine artificial. O resultado não habilita nenhum jogo automaticamente.

## Dados, conjuntos e retorno de lotes

- `python -B -X utf8 scripts/acervo.py --consultar-wikidata` lê os QIDs de `config/fontes.json` sem cache de data, exige dia gregoriano completo, plataforma e país da edição e registra a revisão com `--aplicar`. O campo `artigo` fixa a identidade da página no idioma `wiki`. Sem ID local, exija o caminho exato associado ao título no sistema. A opção é combinável com `--consultar-steam`. Nenhum modelo decide a gravação.
- `python -B -X utf8 scripts/revisao.py` gera JSONL com título, sistema, ID, região e motivo. É a entrada de triagem para revisão humana ou LocalWorker. O comando é offline. As hipóteses do revisor exigem confirmação antes de entrar na base.
- `python -B -X utf8 scripts/arcade.py --baixar --testar --jsonl` usa o [DAT de arcade do FBNeo](https://github.com/libretro/FBNeo/tree/a251c76229f1637e433b93e29845039752771b6d/dats) indicado pela [receita de compilação da versão 44](https://github.com/batocera-linux/batocera.linux/blob/44/package/batocera/emulators/retroarch/libretro/libretro-fbneo/libretro-fbneo.mk). A opção de download obtém somente o DAT ausente e verifica o SHA-256. Depois, omita `--baixar`. Sem `--testar` a consulta se limita aos diretórios dos pacotes. `exato` significa correspondência de nomes, CRC e tamanhos dos membros catalogados. `split` exige investigar o pai. Conjuntos mesclados não confirmados, extras, BIOS e caminhos de busca exigem conferência antes de qualquer troca. O código 3 mantém a revisão aberta.
- `python -B -X utf8 scripts/psx_ccd.py` testa o 7z com CCD, IMG e SUB. `--preparar` extrai o conjunto em `.retrodata-local/psx/<SHA-256>/`, verifica os arquivos e não publica entradas duplicadas. O suporte do núcleo ao CCD precisa ser conferido no aparelho. Os testes 7z usam `C:/Program Files/7-Zip/7z.exe`.
- `python -B -X utf8 scripts/controles.py --detalhes` confronta controles avulsos com controles de nomes atuais e SHA-256 integral do jogo. `--aplicar` reserva os antigos comprovados e corrige nomes internos confirmados. Ambiguidades ou hashes divergentes ficam pendentes.
- `python -B -X utf8 scripts/restaurar.py ID_DO_LOTE` verifica o plano e simula a reversão. `--aplicar` reabre o lote para desfazê-lo. O identificador é o nome hexadecimal da pasta de backup. Reverta primeiro os lotes mais recentes que afetaram os mesmos arquivos. Em caso de erro, verifique o marcador e os hashes antes de repetir. A restauração local não desfaz commits do Git.

## Integração por manifesto de scraper

Para imagens PNG ou JPEG, o scraper externo deposita os arquivos em `.retrodata-local/entrada/<sistema>/media/` e escreve `manifesto.json` ao lado da pasta `media`. Um exemplo fictício mostra a mesma entrada em dois papéis.

```json
{
  "versao": 1,
  "sistema": "nes",
  "itens": [
    {"jogo": "./Exemplo.nes", "campo": "image", "entrada": "./media/image/foto.png"},
    {"jogo": "./Exemplo.nes", "campo": "mix", "entrada": "./media/image/foto.png"}
  ]
}
```

O chamador executa `python -B -X utf8 scripts/entrada.py --sistema nes --manifesto`, verifica o JSON e acrescenta `--aplicar` para efetivar. A pasta de destino deve existir. O script exige mapeamento de todas as mídias reconhecidas da entrada, recusa conflitos e mantém papéis existentes. O arquivo novo usa título e sufixo do hash. A segunda associação reutiliza a mesma imagem. O manifesto e as entradas continuam na área local. Não foi encontrado um processo de scraper versionado para instalar esse chamador automaticamente.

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

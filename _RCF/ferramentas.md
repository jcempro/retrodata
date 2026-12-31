<!-- JeanCarloEM · https://github.com/jcempro/retrodata · MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso e distribuição sob os termos da licença, sem garantia. Referência RCF.md. -->
# Ferramentas e integridade

A descrição do fluxo identifica o código observado. Os requisitos numerados definem os limites de uma execução conforme. Os casos de risco da [inspeção](../.ia.rules/state/requests/FT-001/diagnostico.md) antecedem qualquer uso no acervo.

## Português e índice BR

[bindBRs.ps1](../roms/bindBRs.ps1) usa PowerShell, sem parâmetros, a partir do local do script. Percorre arquivos por extensão, inclui nomes de controles `.sha256`, ignora diretórios de mídia, temporários e itens de sistema selecionados. Procura tokens como `BR`, `pt-br`, `Brazil`, `Brasil` e `Portuguese`. Limpa o título até o primeiro `[`, `(` ou ponto, agrupa pelo caminho, ordena, elimina repetições e substitui [brs.json](../roms/brs.json) por arquivo temporário UTF-8. Erros individuais permitem resultado parcial.

**F01.** O índice DEVE representar diretórios como objetos e `arquivos` como lista de nomes únicos, inclusive para um só valor. O leitor DEVE aceitar a string unitária legada como lista de um elemento. Resolver sistema pelo primeiro segmento, conservar subpastas e distinguir homônimos. Uma varredura parcial NÃO DEVE substituir silenciosamente um índice completo. [PENDENTE-CODIGO]

**F02.** O marcador DEVE ser tratado como indício nominal. Preservar `PT` e outras variantes explícitas, exigir confirmação de tradução quando houver ambiguidade e rejeitar inferência por substring ou título truncado em conflito. Uma execução de teste DEVE cobrir título com ponto, acento, duas subpastas homônimas, controle sem jogo e índice antigo com valor escalar. [PENDENTE-CODIGO]

## Normalização

[NormalizaNomesROMs.ps1](../roms/NormalizaNomesROMs.ps1) usa `pwsh`, mutex global, diretório corrente como raiz de sistemas e índice BR junto ao script. Carrega árvores de integridade e catálogos filhos, enumera candidatos recursivamente, associa XML, calcula nomes, processa mídia, agrupa hashes, trata duplicatas e sincroniza controles e arquivos pendentes. A função de tradução externa existe sem chamada no fluxo principal.

| Invocação observada | Efeito relevante |
| --- | --- |
| `-VerifyOnly` | Seleciona ramos de análise, inclusive se combinado com `-Fix`. Não comprova ausência de efeitos em qualquer ambiente |
| Sem opções | Há caminhos de renomeação, deduplicação com remoção, atualização de XML e gravação de integridade |
| `-Fix` | Acrescenta reparos, manutenção física de mídia e limpeza de órfãos |
| `-WhatIf` | A declaração de suporte não garante proteção de todas as operações de arquivo |

**F03.** A execução DEVE delimitar raiz e sistemas por seleção positiva, excluir árvores de ferramentas, dependências e arquivos internos de jogos e respeitar as exceções por sistema. Com `-VerifyOnly`, o estado anterior e posterior DEVE ser idêntico, inclusive controles, bytes, nomes e XML, sem tradução remota. Falha de enumeração, XML inválido ou erro individual DEVE impedir aprovação pelo código de saída isolado. [PENDENTE-CODIGO]

**F04.** Nos arquivos elegíveis, a geração do nome DEVE preservar identidade, edição, disco, revisão e extensões funcionais. A composição local usa título seguro, idioma entre parênteses quando comprovado, ID entre colchetes quando existente e cadeia de extensões. Conferir `name`, ID do XML e nome físico antes de substituir. A prioridade local BR, PT, USA só desempata marcadores equivalentes confirmados. NÃO DEVE haver fabricação de ID, perda de distinção ou troca de conteúdo por colisão. [PENDENTE-CODIGO]

**F05.** Na normalização de mídia aprovada, o nome DEVE usar a primeira base válida entre `title`, `name` e nome físico do jogo, compatibilizada com o sistema de arquivos, seguida de hífen, últimos 12 hexadecimais maiúsculos do SHA-256 e extensão original verificada. Manter a subpasta. Em colisão, comparar o hash inteiro e impedir sobrescrita. Um nome funcional exigido pelo consumidor prevalece sobre esse padrão. [PENDENTE-CODIGO]

**F06.** A seleção de sobrevivente DEVE ocorrer apenas entre equivalentes intercambiáveis, por ausência de marcas de cópia, adequação nominal, coerência do XML, proximidade estrutural, menor alteração e caminho estável, nessa ordem. Reavaliar referências e hash após renomeação. Caso de teste com conteúdo idêntico exigido por dois sistemas DEVE conservar os dois caminhos. [PENDENTE-CODIGO]

**F07.** O controle adjacente `<arquivo>.sha256` DEVE registrar 64 hexadecimais, dois espaços e nome completo com caixa preservada, sem perda de Unicode. Nas árvores virtuais de `windows` e `steam`, segmentos relativos formam objetos e folhas associam nome a hash. O inventário DEVE localizar tanto o legado interno `<pasta>/<pasta>.sha256.json` quanto o adjacente `<pasta>.sha256.json`, explicitar divergências e impedir gravação concorrente de duas autoridades. NÃO DEVE calcular hash da própria árvore nem tratar objeto vazio como prova de integridade. [PENDENTE-CODIGO]

**F08.** Testes em cópia isolada DEVEM cobrir conflito de caixa, destino ocupado com conteúdo distinto, XML compartilhado, mídia referida apenas por extensão, interrupção entre troca e gravação e repetição sem diferenças. Registrar diagnóstico por item com origem, destino, ação, razão, resultado e reversão. Descrição e outros dados locais NÃO DEVEM sair para tradução sem autorização. [PENDENTE-CODIGO]

## Outros instrumentos

**F09.** O utilitário local ignorado `roms/fbneo/rename.neogeo.ps1` DEVE ficar fora da normalização de conjuntos dependentes de nome curto. Recebe `-Sufixo` e `-DiretorioBase` (padrão atual), percorre ZIP, 7z, CP2 e MVS, testa permissão com arquivo temporário e não sincroniza XML. A divergência entre `-Confirmar` e `$Confirm` impede confiar na confirmação. Até a simulação testa escrita. [PENDENTE-CODIGO]

**F10.** `roms/utilitários-conversor/` DEVE permanecer ferramenta externa. O lote `CUE-GDI-ISO to CHD.bat` busca CUE, GDI e ISO recursivamente e chama `chdman createcd` com saída pelo nome-base no diretório corrente. Verificar tipo de disco, comando compatível, todas as pistas e colisão entre subpastas antes do uso. `namDHC.exe` e seu INI guardam preferências locais. `PSX2PSP` contém recursos para PBP. Saída autorizada DEVE ser separada, validada por leitura e teste no alvo, sem substituir a entrada. Não executar em massa nem adotar caminhos absolutos do INI. [PENDENTE-CODIGO]

**F11.** Os arquivos `.pc` locais encaminham diretório e executável a `windows.launcher.sh`. A validação DEVE conferir o despachante, destino e argumentos, Bash, Wine, prefixo em `/userdata/saves/windows/`, `config.sh` opcional, cache de dependências, Winetricks, registro, logs e estado. Uma falha de inicialização ou importação NÃO DEVE ser marcada como sucesso. Tentativas sem DXVK ou por software exigem registro separado. O `launch.sh` particular de Broforce usa prefixo próprio e requer avaliação independente. [PENDENTE-CODIGO]

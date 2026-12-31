<!-- JeanCarloEM · https://github.com/jcempro/retrodata · MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso e distribuição sob os termos da licença, sem garantia. Referência RCF.md. -->
# Verificação da FT-001

[Origem e decisão](registro.md) · [Diagnóstico](diagnostico.md) · [Entrada normativa](../../../../RCF.md) · [Mapa de implementação](../../traceability/rcf-map.json)

Em 31/12/2026, a especificação de referência foi registrada em `b75c059804` na branch de desenvolvimento local. A base original `390d2421af` não tinha contrato de produto ou guia. A distribuição conferida em `44564ffc1a` preservou os 222 caminhos declarados, sem personalização. Conferência dos blobs Git normalizados em UTF-8/LF com os 221 hashes do mapa de distribuição, que exclui a própria assinatura. Os 219 hashes do manifesto de atualização também coincidiram.

| Diretriz da solicitação | Cobertura | Evidência ou limite |
| --- | --- | --- |
| 1 e 2 · Estado e Git | E01–E02, E04, E08 | Inventário de rastreados, ignorados e arquivos ausentes. Nenhuma mudança de produto no delta |
| 3 · Instrumentos | F01–F11 | Leitura estática e entradas, dependências e efeitos no diagnóstico. Sem execução de terceiros |
| 4 · Escopo | G01–G02, E01–E03 | Administração, integração, configurações e ativos separados |
| 5 · Batocera | S01–S10 | Fontes oficiais, exemplos, DAT, conferência parcial de BIOS. Versão instalada a confirmar |
| 6 · Catálogo | C01–C09 | Oito XML locais e Atari no Git, divergências separadas do estado desejado |
| 7 · Governança | G03–G04, todos os módulos | Leitor oficial, rastreio e estado do consumidor |
| 8 · Preservação | E04–E08, F03–F08 | Identidade, isolamento, divergência, rollback e idempotência como critérios da fase técnica |
| 9 · Publicação | Adendo 01 | Branch dev, sem incluir as exclusões já existentes. A prova remota é a referência Git publicada |

## Verificações reproduzíveis

- `npm run agent:rcf` encontrou a entrada e quatro módulos. `npm run agent:rcf:trace -- validate` reconheceu 42 de 42 unidades em estado pendente de implementação integral. Conferência independente de ID, caminho, FT, links e âncoras. Casos em memória com `inspectRcf` aceitaram legado monolítico e exceção justificada, recusaram exceção sem motivo, módulo órfão, link e âncora quebrados. Uma menção incidental ao RCF não dispara edição. Sem atribuição de LocalWorker nesta execução.
- Exemplo do README com PowerShell 7.7.0 reproduziu os oito sistemas e 1.486 jogos. O parser leu os PowerShell sem erro sintático. Bash em modo de análise encontrou as três falhas do diagnóstico. Node 22.21.0 executou os leitores locais, abaixo do alvo 24+ informado pela distribuição. A falha da consulta de atualização não estabelece sua causa.
- Conferir `git diff --name-status 390d2421af..HEAD` e `git status --short` separadamente. O único resíduo local autorizado é a ausência de 14 arquivos de Atari. Nenhum resultado de análise estática certifica o aparelho.

## Custo da nova referência

Tiktoken 0.13.0, o200k_base, UTF-8/LF, após aplicação do marcador. Índice de 3.030 bytes e 713 tokens. Estrutura 4.831 e 1.124, catálogos 5.000 e 1.211, sistemas 5.805 e 1.410, ferramentas 7.240 e 1.750. Total de 25.906 bytes e 6.208 tokens pela soma dos arquivos. Antes, zero cobertura normativa do produto. A leitura de índice e catálogos consome 1.924 tokens em duas leituras contra 6.208 para a referência integral. A escolha modular mantém o contexto de cada exceção e evita carregar evidência histórica ou ferramentas em uma consulta sobre XML. Uma reorganização completa continua a exigir as quatro áreas. Sem medição de latência ou custo pago.

Os contextos transitórios do primeiro commit foram incorporados ao contrato, diagnóstico, estado e provas. O pedido e o adendo permanecem íntegros. A autorização do adendo se limita ao tratamento do Git. A FT-002 permanece bloqueada até validação e nova autorização humana.

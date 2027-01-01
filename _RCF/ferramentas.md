<!-- JeanCarloEM · https://github.com/jcempro/retrodata · MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso e distribuição sob os termos da licença, sem garantia. Referência RCF.md. -->
# Ferramentas e integridade

A descrição do fluxo identifica o código observado. Os requisitos numerados definem os limites de uma execução conforme. Os casos de risco da [inspeção](../.ia.rules/state/requests/FT-001/diagnostico.md) antecedem qualquer uso no acervo.

## Português e índice BR

[bindBRs.ps1](../roms/bindBRs.ps1) parte do local do script e seleciona sistemas com catálogo. Ignora controles avulsos, temporários, mídias e binários internos de Windows. Mantém pontos e acentos do título. A leitura aceita valores escalares legados. A escrita usa listas e recusa uma leitura que perderia títulos anteriores.

**F01.** O índice DEVE representar diretórios como objetos e `arquivos` como lista de nomes únicos, inclusive para um só valor. O leitor DEVE aceitar a string unitária legada como lista de um elemento. Resolver sistema pelo primeiro segmento, conservar subpastas e distinguir homônimos. Uma varredura parcial NÃO DEVE substituir silenciosamente um índice completo. [1e8e6f8]

**F02.** O marcador DEVE ser tratado como indício nominal. Preservar `PT` e outras variantes explícitas, exigir confirmação de tradução quando houver ambiguidade e rejeitar inferência por substring ou título truncado em conflito. Uma execução de teste DEVE cobrir título com ponto, acento, duas subpastas homônimas, controle sem jogo e índice antigo com valor escalar. [PENDENTE-CODIGO]

## Normalização

[NormalizaNomesROMs.ps1](../roms/NormalizaNomesROMs.ps1) separa cartuchos de mídia. A [manutenção](../MANUTENCAO.md) usa [acervo.py](../scripts/acervo.py) para datas, metadados e referências. [entrada.py](../scripts/entrada.py) compara conteúdo antes da importação. O histórico do fluxo anterior está no [diagnóstico](../.ia.rules/state/requests/FT-001/diagnostico.md).

| Invocação observada | Efeito relevante |
| --- | --- |
| `-VerifyOnly` | Simula também em combinação com `-Fix` |
| Sem opções | Analisa sem gravar nomes, controles ou XML |
| `-Fix` | Com sistemas explícitos, troca nomes de cartuchos elegíveis e sincroniza controles. Com `-Midias`, aplica somente o fluxo Python, sem recolhimento |
| `-WhatIf` | Seleciona a simulação |

**F03.** A execução DEVE delimitar raiz e sistemas por seleção positiva, excluir árvores de ferramentas, dependências e arquivos internos de jogos e respeitar as exceções por sistema. Com `-VerifyOnly`, o estado anterior e posterior DEVE ser idêntico, inclusive controles, bytes, nomes e XML, sem tradução remota. Falha de enumeração, XML inválido ou erro individual DEVE impedir aprovação pelo código de saída isolado. [PENDENTE-CODIGO]

**F04.** Nos arquivos elegíveis, a geração do nome DEVE preservar identidade, edição, disco, revisão e extensões funcionais. A composição local usa título seguro, idioma entre parênteses quando comprovado, ID entre colchetes quando existente e cadeia de extensões. Conferir `name`, ID do XML e nome físico antes de substituir. A prioridade local BR, PT, USA só desempata marcadores equivalentes confirmados. NÃO DEVE haver fabricação de ID, perda de distinção ou troca de conteúdo por colisão. [PENDENTE-CODIGO]

**F05.** Na normalização de mídia aprovada, o nome DEVE usar a primeira base válida entre `title`, `name` e nome físico do jogo, compatibilizada com o sistema de arquivos, seguida de hífen, últimos 12 hexadecimais maiúsculos do SHA-256 e extensão original verificada. Manter a subpasta. Em colisão, comparar o hash inteiro e impedir sobrescrita. Um nome funcional exigido pelo consumidor prevalece sobre esse padrão. [PENDENTE-CODIGO]

**F06.** A seleção de sobrevivente DEVE ocorrer apenas entre equivalentes intercambiáveis, por ausência de marcas de cópia, adequação nominal, coerência do XML, proximidade estrutural, menor alteração e caminho estável, nessa ordem. Reavaliar referências e hash após renomeação. Caso de teste com conteúdo idêntico exigido por dois sistemas DEVE conservar os dois caminhos. [PENDENTE-CODIGO]

**F07.** O controle adjacente `<arquivo>.sha256` DEVE registrar 64 hexadecimais, dois espaços e nome completo com caixa preservada, sem perda de Unicode. Nas árvores virtuais de `windows` e `steam`, segmentos relativos formam objetos e folhas associam nome a hash. O inventário DEVE localizar tanto o legado interno `<pasta>/<pasta>.sha256.json` quanto o adjacente `<pasta>.sha256.json`, explicitar divergências e impedir gravação concorrente de duas autoridades. NÃO DEVE calcular hash da própria árvore nem tratar objeto vazio como prova de integridade. [PENDENTE-CODIGO]

**F08.** Testes em cópia isolada DEVEM cobrir conflito de caixa, destino ocupado com conteúdo distinto, XML compartilhado, mídia referida apenas por extensão, interrupção entre troca e gravação e repetição sem diferenças. Registrar diagnóstico por item com origem, destino, ação, razão, resultado e reversão. Descrição e outros dados locais NÃO DEVEM sair para tradução sem autorização. [PENDENTE-CODIGO]

## Outros instrumentos

**F09.** O utilitário local versionado `roms/fbneo/rename.neogeo.ps1` DEVE ficar fora da normalização de conjuntos dependentes de nome curto. Recebe `-Sufixo` e `-DiretorioBase` (padrão atual), percorre ZIP, 7z, CP2 e MVS, testa permissão com arquivo temporário e não sincroniza XML. A divergência entre `-Confirmar` e `$Confirm` impede confiar na confirmação. Até a simulação testa escrita. [PENDENTE-CODIGO]

**F10.** `roms/utilitários-conversor/` DEVE permanecer ferramenta externa. O lote `CUE-GDI-ISO to CHD.bat` busca CUE, GDI e ISO recursivamente e chama `chdman createcd` com saída pelo nome-base no diretório corrente. Verificar tipo de disco, comando compatível, todas as pistas e colisão entre subpastas antes do uso. `namDHC.exe` e seu INI guardam preferências locais. `PSX2PSP` contém recursos para PBP. Saída autorizada DEVE ser separada, validada por leitura e teste no alvo, sem substituir a entrada. Não executar em massa nem adotar caminhos absolutos do INI. [PENDENTE-CODIGO]

**F11.** Os arquivos `.pc` locais encaminham diretório e executável a `windows.launcher.sh`. A validação DEVE conferir o despachante, destino e argumentos, Bash, Wine, prefixo em `/userdata/saves/windows/`, `config.sh` opcional, cache de dependências, Winetricks, registro, logs e estado. Uma falha de inicialização ou importação NÃO DEVE ser marcada como sucesso. Tentativas sem DXVK ou por software exigem registro separado. O `launch.sh` particular de Broforce usa prefixo próprio e requer avaliação independente. [PENDENTE-CODIGO]

## Automação local · FT-002, adendo 13

**F12.** O monitor DEVE observar apenas fontes declaradas, reunir eventos até estabilização e revalidar as entradas antes da publicação. Reutilizar os fluxos de arcade e de mídia. Impedir publicações concorrentes do monitor, perda de cobertura e reprocessamento ocioso. Preservar a última entrega válida diante de falhas. A triagem de mídias NÃO DEVE importar sem seleção explícita. No Batocera, falhas de sessão DEVEM gerar diagnóstico local limitado e deduplicado, sem bloquear o jogo, relançar processos ou gravar durante a simulação. [4169453]

**F13.** O scraper DEVE preparar e conferir suas dependências em ambiente privado, restringir fontes e tamanhos, distinguir mercado de idioma e usar identidade inequívoca. A etapa de coleta DEVE entregar dados ao fluxo de entrada e transação do projeto, com controle de conteúdo, nome e hash, preservação dos originais e possibilidade de simular. Correções de nome de exibição ou região DEVEM exigir identificação forte da edição. A automação NÃO DEVE executar comandos arbitrários do manifesto, adivinhar tradução, renomear conjuntos de arcade nem substituir um papel de mídia ocupado. [fbab8ac]

## Homologação central · FT-002, adendo 18

**F14.** A homologação no Batocera 44 DEVE agregar hardware, montagem e gravação, scripts e configurações do alvo, catálogos, BIOS, emuladores e diagnósticos Windows e arcade. Separar evidência automática, falha e teste físico pendente. Publicar de forma atômica log central limitado, sem credenciais ou saída bruta privada, em SHARE, legível pelo Windows. Automação recorrente NÃO DEVE iniciar jogos ou alterar preferências. Correção explícita DEVE exigir alvo válido, restringir mudanças a arquivos conhecidos, preservar originais, admitir reversão e verificar o efeito. [051bd61]

## Instalação pelo Windows · FT-002, adendo 19

**F15.** A distribuição pelo Windows DEVE autenticar o destino por SSH, conferir o Batocera 44 antes de instalar, usar SHARE com alternativa por SSH e verificar a integridade antes da execução. DEVE preservar originais, proteger atualizações concorrentes, reverter falha de instalação, confirmar a habilitação do serviço e recolher somente diagnóstico completo novo do pacote verificado. A repetição NÃO DEVE duplicar arquivos idênticos, expor credenciais ou alterar preferências de jogo. [b221279]

## Caixas tridimensionais · FT-002, adendo 20

**F16.** Para papéis vagos de capa, o scraper DEVE preferir caixa 3D do ScreenScraper com identidade, sistema e mercado conferidos. DEVE respeitar os limites da fonte, manter as alternativas gratuitas, preservar referências ocupadas e reutilizar a transação de mídia por conteúdo. Credenciais NÃO DEVEM integrar código, configurações versionadas, argumentos, pacotes ou relatórios. [df28798]

## Fontes públicas de caixas · FT-002, adendo 21

**F17.** Na ausência de caixa 3D válida do ScreenScraper, inclusive sem acesso à API, o coletor DEVE tentar automaticamente fontes gratuitas sem credenciais antes de recorrer a capas planas. A seleção pública DEVE exigir sistema, título, edição e mercado compatíveis, rejeitar ambiguidade, validar índices e bytes e manter a transação, os hashes e o controle de duplicidade de F13 e F16. Uma indisponibilidade isolada NÃO DEVE impedir a próxima fonte elegível. [c5198a6]

## Reutilização no Git · FT-002, adendo 22

**F18.** O Git DEVE rastrear scripts próprios, configurações portáveis, catálogos ativos, listas, categorias, encaminhadores e mapas de integridade válidos do projeto. A admissão em roms DEVE usar uma lista permitida por função e caminho. O controle anterior ao commit DEVE acusar ausências e bloquear jogos de qualquer extensão, BIOS, músicas, vídeos, relatórios privados e cópias de segurança, inclusive em inclusão forçada. Preservar as imagens já rastreadas e a suspensão de leitura do ID 81459. [PENDENTE-CODIGO]

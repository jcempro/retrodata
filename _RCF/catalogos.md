<!-- JeanCarloEM · https://github.com/jcempro/retrodata · MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso e distribuição sob os termos da licença, sem garantia. Referência RCF.md. -->
# Catálogos e mídias

## Modelo local de intercâmbio

O perfil de escrita abaixo restringe o conjunto aceito por [EmulationStation](https://github.com/batocera-linux/batocera-emulationstation/blob/master/GAMELISTS.md) para manter a árvore portátil. O [registro de metadados](https://github.com/batocera-linux/batocera-emulationstation/blob/master/es-app/src/MetaData.cpp) da versão implantada determina o significado dos campos. A pasta `media/` por sistema e os nomes atuais são convenções locais.

**C01.** Cada catálogo ativo DEVE ser `roms/<sistema>/gamelist.xml`, XML bem formado com raiz única `gameList`. Ler sem resolver entidades externas. Cada `game` DEVE ter um `path` único no sistema e um `name` não vazio. `folder` descreve diretório. Preservar ordem significativa, atributos, comentários, `provider`, extensões, favoritos, estado oculto, estatísticas, acentos e quebras de descrição. Novos arquivos usam UTF-8 e texto escapado. [1e8e6f8]

**C02.** A chave DEVE combinar sistema e caminho relativo completo, incluindo subpastas. Escrever `./` e separador `/`, com caixa exata em cada segmento. Recusar saídas da raiz, unidades locais, colisões e travessias. Caminho legado absoluto reconhecido pelo leitor DEVE ser mapeado sem ambiguidade antes de conversão. A resolução DEVE conferir o tipo esperado, inclusive diretório de jogo quando o sistema o admitir. [PENDENTE-CODIGO]

**C03.** `name` DEVE conservar o título para exibição e `desc` a descrição. `developer`, `publisher`, `genre`, `players`, região e idioma dependem da fonte. Novas notas `rating` DEVEM ser decimais de 0 a 1. Datas completas usam `AAAAMMDDThhmmss` com calendário válido. Data parcial, sentinela ou idioma incerto DEVE permanecer identificado como tal até confirmação, sem inventar precisão. Preservar a distinção entre país, idioma, tradução, revisão, disco, ID do provedor, `hash` e `md5`. [1e8e6f8]

**C04.** A reconciliação DEVE partir do caminho real, confirmar identidade do jogo e usar evidência independente para recuperar associações perdidas. ID explícito, integridade, sistema, edição e disco restringem candidatos. Título semelhante ou nome-base compartilhado NÃO DEVE decidir um empate. Emitir ausente, não catalogado, duplicado ou ambíguo com motivo e conservar a entrada enquanto faltar prova. [PENDENTE-CODIGO]

## Imagem, fotografia e outros recursos

**C05.** A associação DEVE usar campos de caminho admitidos pelo leitor. `image` identifica a imagem principal, `thumbnail` a miniatura ou caixa exibida pelo tema, `marquee` a arte de identificação e `video` a prévia. Foto, captura, capa e composição DEVEM manter o papel indicado pela fonte. `fanart`, `manual` e demais campos exigem suporte da versão para exibição. Campos de scraper como `mix` e `extra1` DEVEM ser preservados e contados entre as referências mesmo sem suporte comprovado pelo tema. [1e8e6f8]

**C06.** Cada mídia referida DEVE existir, ser legível, ter conteúdo coerente com a extensão e abrir no consumidor previsto. Conferir assinatura e decodificação de PNG/JPEG, contêiner e codecs de vídeo, leitura do manual e proporção no tema. Divergência DEVE gerar revisão sem transcodificar ou substituir o original. Novas derivações autorizadas preservam proporção, orientação e transparência aplicável. [PENDENTE-CODIGO]

**C07.** Uma mídia PODE servir a vários campos e jogos. Mudança de caminho DEVE atualizar todas as referências do conjunto, inclusive as compartilhadas e extensões reconhecidas, sem substituição textual global. Mídia sem referência direta DEVE ser confrontada com temas, coleções, metadados auxiliares e outras versões antes de qualquer decisão. Manter nomes funcionais quando o consumidor depender deles. [PENDENTE-CODIGO]

## Sincronização

**C08.** A edição DEVE ocorrer sem gravação concorrente do EmulationStation. Reabrir o XML, comparar campos preservados, resolver caminhos com caixa exata e verificar coleções `system/configs/emulationstation/collections/custom-*.cfg`. Depois de atualizar a lista no alvo, conferir persistência do título, miniatura, detalhe e início de jogo representativo por sistema. [PENDENTE-CODIGO]

**C09.** A exportação DEVE respeitar o formato do consumidor. `*_gamestick.csv` usa vírgula, sem cabeçalho, nome do arquivo, duas colunas de título, sistema e coluna final vazia. `*_export.csv` tem cabeçalho e separador `;`. `metadata.txt` agrupa dados por coleção e jogo com `file` relativo. Comparar como multiconjunto com duplicidade, aspas e acentos preservados. Colisão ao perder subdiretório DEVE impedir exportação ambígua. Registro histórico divergente NÃO DEVE substituir o catálogo ativo automaticamente. [PENDENTE-CODIGO]

## Coleções · FT-002, adendo 16

**C10.** A classificação DEVE cobrir os jogos dos catálogos por gênero, reunir os sinônimos de Beat 'em up e permitir associações independentes a Coop e Versus com quantidades suportadas por modo e edição. A contagem isolada NÃO DEVE provar cooperação ou disputa. Separar alternância e simultaneidade, registrar fontes, divergências e lacunas. Coleções personalizadas DEVEM referenciar caminhos exatos, sem duplicar ROMs ou entradas, preservar escolhas manuais, admitir simulação, reversão e repetição estável. [PENDENTE-CODIGO]

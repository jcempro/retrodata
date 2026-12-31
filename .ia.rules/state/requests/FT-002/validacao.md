<!-- JeanCarloEM · https://github.com/jcempro/retrodata · MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso e distribuição sob os termos da licença, sem garantia. Referência RCF.md. -->
# FT-002 · Verificação local em 31/12/2026

O escopo aprovado está no [registro](registro.md). A base em `dev` foi `7e0d018bce`. As exclusões do Atari já integravam essa base. Nenhuma intervenção desta frente atingiu essa pasta. Os dados representam o acervo local no volume exFAT, incluindo ignorados. Um clone isolado não contém o acervo.

## Resultado mensurável

| Sistema | Jogos | Referências | Caminhos antes | Caminhos depois | Sem data |
| --- | ---: | ---: | ---: | ---: | ---: |
| FBNeo | 1.238 | 13.280 | 8.150 | 7.061 | 17 |
| Mega Drive | 48 | 662 | 495 | 447 | 1 |
| N64 | 11 | 126 | 113 | 102 | 0 |
| NES | 24 | 305 | 244 | 220 | 2 |
| PS2 | 46 | 520 | 392 | 346 | 2 |
| PSX | 41 | 538 | 408 | 367 | 1 |
| SNES | 55 | 711 | 535 | 480 | 9 |
| Windows | 23 | 162 | 131 | 112 | 3 |
| **Total** | **1.486** | **16.304** | **10.468** | **9.135** | **35** |

O inventário inicial reconheceu 14.269 arquivos. Por tamanho e SHA-256, havia 3.101 grupos repetidos, 1.223 deles entre pastas diferentes. No conjunto ativo, os 1.148 grupos repetidos deram lugar a um caminho por conteúdo e sistema. A conferência final resolveu a caixa física dos caminhos e comparou os XMLs com a cópia anterior, substituindo cada referência pelo identificador de conteúdo obtido no inventário. Para tamanhos únicos sem mudança foi exigido o mesmo caminho. Nenhuma diferença de conteúdo ou papel foi detectada. Das 16.304 referências, 1.909 mudaram de caminho. Os dados auxiliares acompanharam a associação.

Houve dois lotes de mídia. O segundo preservou a disponibilidade de 232 caminhos que já tinham uma cópia rastreada. Nenhum vínculo anteriormente atendido por arquivo versionado passou a depender exclusivamente de ignorados. Corrigidas duas extensões ativas com verificação de decodificação e preservação dos originais. Cinco discrepâncias de assinatura em itens fora do catálogo ativo ficaram para revisão.

A reserva recebeu 1.910 cópias não rastreadas do FBNeo, com sobrevivente ativo idêntico, totalizando 1.194.820.616 bytes. O espaço continua ocupado. Permanecem 12.361 arquivos de mídia reconhecidos sob `roms/`. A unicidade medida vale para os caminhos ativos em cada sistema. Cópias históricas, controles, dependências e arquivos sem consumidor comprovado permanecem preservados.

## Reprodutibilidade

- `02918d8450` corrigiu 38 datas completas do FBNeo, uma sentinela de Windows, cinco nomes em CSV e dois caminhos de PS2 no TXT. O processamento posterior dos oito arquivos de origem em cópia de ensaio reproduziu os resultados. A [Steam](https://store.steampowered.com/app/2067350/Phantom_Breaker_Battle_Grounds_Ultimate/) confirmou 17/04/2025 para PC. A associação de AppID foi registrada em `config/fontes.json` e a consulta automatizada conferiu a data. Os 35 casos sem data tampouco tinham `release` nos respectivos TXT.
- `95b6098c98` implementou a automação. Os 19 testes de integração e unidade passaram em Python 3.14 e PowerShell 7, incluindo falha induzida e reversão, colisão, replay, escalar legado, subpastas homônimas, XML, CDATA e cache Steam simulado. A rotina do acervo não chama LLM. O LocalWorker recebeu uma revisão independente em leitura, sem autoridade de escrita.
- `c1dac7bb3b` conciliou os oito catálogos e seis TXT. A segunda simulação de mídias ativas, extensões e complementos resultou em zero alterações nos oito sistemas. O ensaio de recolhimento repetido foi executado em cópia isolada. Os arquivos reais de reserva foram conferidos pelo plano e pelo tamanho, com SHA-256 verificado na movimentação. As referências originalmente rastreadas foram verificadas novamente contra o índice.
- `90abfd6495` sincronizou C01, C03, C05, E07 e F01. Os demais marcadores continuam pendentes de prova completa. O [guia operacional](../../../../MANUTENCAO.md) descreve simulação, escrita, consulta, importação e reversão.

Os materiais locais de recuperação ficam em `.retrodata-local/`. A pasta `ft002` guarda as cópias iniciais. Os lotes de mídia foram `4a204c878e6742de9027da33205e5020` e `e3cc00b2a4d74854bc5686e1bbc59404`, nessa ordem. Seus planos têm os hashes de conferência. Os binários e os backups não integram os commits.

## Limites e próximos passos

O perfil conferiu nove BIOS de PSX, PS2 e Neo Geo. O [verificador da versão 44](https://github.com/batocera-linux/batocera.linux/blob/44/package/batocera/core/batocera-scripts/scripts/batocera-systems#L133-L142) aceita a variante de `scph1001.bin` antes sinalizada. Os 23 lançadores apontam para destinos presentes e passaram pela análise sintática Bash junto com o despachante. A execução real de Wine, o despachante personalizado de `.pc`, a persistência de saves, o tema e os núcleos dependem do aparelho. Nenhuma troca de emulador foi inferida da lista de plataformas.

O verificador mantém pendências por 144 assinaturas incompatíveis com ZIP no FBNeo (115 MVS e 29 CP2), 1.191 nomes com ID para confronto com o DAT e um pacote PSX em 7z. Os grupos se sobrepõem. Não houve conversão nem renomeação especulativa. Permanecem para auditoria os controles órfãos da base, arquivos de histórico e consumidores implícitos. Os 21 valores escalares do índice BR foram convertidos em listas sem suprimir entradas antigas. As exportações históricas ficaram intactas.

| Prioridade | Melhoria proposta | Critério de utilidade |
| --- | --- | --- |
| 1 | Importar DAT exato do núcleo e identificar conjuntos pai, clones e BIOS por conteúdo | Distinguir nome incorreto, variante legítima e pacote incompatível antes de qualquer troca |
| 2 | Integrar a verificação de entrada ao scraper e guardar manifesto por jogo e papel | Não copiar de novo uma imagem já conhecida, mesmo que o fornecedor altere o nome |
| 3 | Integrar fontes abertas com identificadores de edição, plataforma, região e precisão de data | Preencher lacunas com origem rastreável, conservando divergências para decisão |
| 4 | Criar restauração assistida por plano e conferência de hashes | Recusar sobreposição de mudanças posteriores e demonstrar restauração completa em cópia |
| 5 | Oferecer fila opcional de casos ambíguos ao LocalWorker | Enviar somente os campos necessários e exigir evidência determinística antes de aplicar sugestões |

<!-- JeanCarloEM · https://github.com/jcempro/retrodata · MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso e distribuição sob os termos da licença, sem garantia. Referência RCF.md. -->
# Diagnóstico do acervo em 31/12/2026

Referências — [solicitação e adendo](registro.md), [contrato do produto](../../../../RCF.md). Base Git `390d2421af`, Windows, volume exFAT. Os números abaixo descrevem esta cópia e ficam separados do contrato permanente.

## Cobertura e método

A base tem 420 arquivos rastreados, dos quais 400 em `roms/`, incluindo 360 imagens. O índice Git conserva 14 arquivos ausentes de `roms/atari2600/`. O XML lido diretamente do commit contém 9 jogos e 93 referências de mídia. Os dois CSV e as dez imagens de Atari também foram inventariados no histórico. Essas entradas ficam fora das contagens locais abaixo.

Confronto de `git ls-files`, `git ls-files -o -i --exclude-standard`, enumeração física sem seguir links, leitura de configurações, XML, CSV, TXT e cabeçalhos binários. Entre os ignorados, 86.559 arquivos em `roms/`, 6.262 em `themes/`, 2.864 em `bios/`, 63 em `media/` e 16 em `shaders/`. Dos ignorados em `roms/`, 67.827 pertencem a Windows e 193 ao conversor. Em `media/musics/` há 53 M4A e 10 MP3. Em `music/` há apenas marcador e arquivo de sistema. A cópia não demonstra reprodução dessas faixas no menu.

O `.gitignore` reabre os sistemas, catálogos, CSV e `metadata.txt`. A regra ampla de `roms/**` ainda exclui diretórios ancestrais de mídia. `git check-ignore -v --no-index roms/nes/media/image/new.png` identifica essa exclusão apesar das exceções posteriores. Imagens e scripts já rastreados permanecem no índice. O lançador compartilhado, os arquivos `.pc` e o renomeador de arcade ficam fora de um clone. `.gitattributes` define CRLF geral e LF para `.sh`. Não há regra equivalente para `.pc`. O arquivo de sincronização observado na raiz exige conferir se há escritor ativo antes de alterar dados.

## Catálogos disponíveis

| Sistema | Jogos | Referências de mídia | Caminhos de mídia distintos | Contêiner ou entrada |
| --- | ---: | ---: | ---: | --- |
| fbneo | 1.238 | 13.280 | 8.150 | 1.228 ZIP nominais e 10 7z |
| megadrive | 48 | 662 | 495 | 7z |
| n64 | 11 | 126 | 113 | 7z |
| nes | 24 | 305 | 244 | 7z |
| ps2 | 46 | 520 | 392 | CHD |
| psx | 41 | 538 | 408 | 35 CHD, 5 PBP e 1 7z |
| snes | 55 | 711 | 535 | 7z |
| windows | 23 | 162 | 131 | Arquivos Bash com sufixo .pc |
| **Total local** | **1.486** | **16.304** | **10.468** | **8 catálogos** |

Os oito XML têm raiz `gameList` e dados do provedor. Cada jogo tem nome e um caminho único. Para repetir a conferência, resolver `path` e todos os valores de mídia relativos ao diretório do XML, confrontar com a lista física por igualdade ordinal e contar caminhos distintos separadamente dos usos. Todos os destinos locais coincidiram inclusive em caixa. Foram examinados os campos `image`, `video`, `thumbnail`, `marquee`, `wheel`, `boxart`, `screenshot`, `mix`, `fanart`, `titleshot`, `manual`, `extra1`, `bezel`, `map`, `cartridge` e `boxback`.

- **Datas.** Há 38 valores de `releasedate` com barras no FBNeo e um valor `00000000T000000` no Windows. Revisar a fonte de cada data. As notas preenchidas ficaram na faixa de 0 a 1.
- **Imagens.** Entre 7.308 PNG, 1.119 JPG, 1.244 MP4 e 797 PDF por extensão, a leitura dos 24 bytes iniciais revelou JPEG em `roms/fbneo/media/fanart/Simpsons-DA9D6D081DF0.png` e PNG em `roms/megadrive/media/maps/Sonic The Hedgehog.Bin-C3F25B72BE13.jpg`. Verificar decodificação, hash completo e todos os consumidores antes de corrigir extensão e XML em conjunto.
- **Referências indiretas.** Há 5.380 arquivos sob `media/` dos sistemas sem correspondência direta nos campos avaliados, incluindo controles auxiliares. A contagem não demonstra que sejam descartáveis. Uma segunda conferência, pelos 360 blobs de imagens da base Git, identificou outros cinco PNG com extensão JPG fora das referências diretas. São dois mapas de Sonic no Mega Drive e três de Zelda no NES. Os XML paralelos `gamelist_ARRM.xml`, `gamelist_tempo_old.xml` e exportações por sistema também exigem triagem.
- **Derivados.** Comparação da primeira coluna do GameStick com o nome final do caminho XML aponta três diferenças no N64 (Conker, Diddy Kong Racing e Lylat Wars) e duas no PS2 (Area 51 e Viewtiful Joe). O TXT de PS2 repete as duas referências anteriores. Os demais seis TXT coincidem nos caminhos. Os exports com ponto e vírgula têm 1.300 registros no FBNeo e 25 em Windows, com 1.217 e 22 caminhos atuais, respectivamente, sem correspondência exata. Verificar a finalidade histórica antes de regenerar.

## Execução e dependências

**Arcade.** Os DAT locais Arcade e Neogeo sob `bios/fbneo/` declaram FinalBurn Neo 1.0.0.03. Nenhum dos 1.238 nomes-base catalogados coincide literalmente com as chaves `game/@name` desses DAT. Há 1.191 caminhos com colchetes. Dos 1.228 ZIP nominais, 115 começam com `MVS` seguido de byte nulo e 29 com `CP2` seguido de byte nulo. O leitor ZIP rejeitou esses 144. Nos outros 1.084, comparar o multiconjunto de tamanho e CRC dos membros com os registros DAT forneceu 223 candidatos únicos e 861 sem igualdade integral. Por exemplo, `Actfancr [39942].zip` apontou para `actfancr2`, evidência contra simplesmente retirar o ID. Esse teste não valida os bytes descompactados, a organização de clones ou a versão do núcleo instalado.

Há 13 ZIP extras na raiz de FBNeo, com nomes como `Pgm.zip` e `Stvbios.zip`, candidatos a suporte. `bios/neogeo.zip` existe, sem homônimo na raiz de `roms/fbneo/`. Conferir busca pelo núcleo e dependências antes de qualquer ação. Em SNES existem duas entradas adicionais de Choplifter III, SMC e 7z. A edição PSX de Legacy of Kain em 7z exige revisão de compatibilidade.

**Windows.** Os 23 arquivos `.pc` são Bash com CRLF. `bash --noprofile --norc -n` em memória com LF confirmou erro no marcador `<#` da linha 2 de `windows.launcher.sh` e aspas abertas nas entradas de Mortal Kombat e Rayman Origins. Blazing Chrome aponta para `Blur.exe` ausente na pasta. O caminho relativo `../windows.launcher.sh` depende do diretório de execução. O lançador cria o diretório de prefixo antes de testar sua ausência para `wineboot` e registra o hash de importação mesmo após aviso de falha do registro. O `launch.sh` de Broforce chama Wine diretamente. Os dois desinstaladores BAT internos removem registros e arquivos externos. Nenhum lançador ou instalador foi executado.

**Configuração.** `system/batocera.conf` seleciona pt_BR, teclado br, fuso America/Sao_Paulo, canal stable, Wi-Fi desligado, controle Bluetooth, áudio automático, limite visual de 1080p, opções RetroArch GL, sincronização vertical, proporções automáticas e PCSX2 para PS2. A chave DXVK está comentada. Verificar no alvo os serviços `symlink_manager` e `custom_service_handler`, suporte de vídeo, DNS e opções específicas. As cinco coleções personalizadas não têm linhas de jogo preenchidas.

**BIOS.** Comparação MD5 local com as tabelas de [PSX](https://wiki.batocera.org/systems:psx) e [PS2](https://wiki.batocera.org/systems:ps2). Conferem `scph101.bin`, `scph5500.bin`, `scph5501.bin`, `scph5502.bin` e `scph7001.bin` na raiz de BIOS e `ps2/ps2-0230a-20080220.bin` para o perfil 39. `scph1001.bin` apresentou `dc2b9bf8da62ec93e868cfd29f0d067d`, diferente do alternativo listado `924e392ed05558ffdb115408c263dccf`. A referência alternativa `scph101.bin` coincide. Investigar variante e núcleo, sem concluir corrupção. `SCPH30004R.bin` e `scph30004fr.bin` têm o mesmo MD5 na pasta PS2 e há arquivos mutáveis associados. A conferência é parcial e não substitui a tela de BIOS ausentes do aparelho.

## Instrumentos e riscos

- Os três PowerShell passaram pelo parser 7.7.0. No normalizador, conferir `Load-Gamelists`, `Resolve-XmlCorrelation`, `Invoke-GlobalDeduplication` e `Invoke-MediaMaintenance` antes do uso. A seleção recursiva por extensão alcança também dependências internas. A lista de mídia não inclui `mix` e `extra1`, embora haja coleta genérica de caminhos. A rotina de tradução Google é apenas definida. Existem 188 controles `.sha256` nas raízes dos sistemas sem par de nome literal e um nome interno divergente. Reconciliar por identidade antes de cogitar limpeza.
- O índice BR tem 23 títulos NES, 10 PS2, 27 PSX, 5 SNES e 21 subpastas Windows com `arquivos` escalar. O leitor constrói a chave pelo último segmento e a consulta usa o primeiro. Os 27 JSON internos de integridade do Windows são objetos vazios. `Load-JsonTrees` e `Get-JsonTreePath` usam localizações diferentes. Verificar persistência e Unicode em cópia isolada.
- A leitura dos 1.452 Lua e 29 JavaScript internos de jogos foi limitada à identificação estática de material embarcado. Os Lua pertencem a Shank 2 e Street Fighter X Tekken. Os JavaScript ficam em Shank 2. O pacote PSX2PSP inclui DLL, PBP-base, banco, recursos e fonte Popstation. São terceiros. A [descrição dos instrumentos](../../../../_RCF/ferramentas.md) registra entradas e efeitos das ferramentas pertinentes.
- Não havia `.py` no projeto da base ou nos ignorados. A governança recebida contém dois. `normative-graph.py` usa Git, índice e tiktoken para verificar o grafo, calcular custos e, com `--write`, materializar índice, mapa e região documental. `context_cost_audit.py` lê experimento JSON, textos locais ou revisão Git, compara equivalência e custos com tiktoken e emite JSON e Markdown opcional. `pyproject.toml` configura Ruff. Nenhum desses itens alimenta catálogos.
- A distribuição de governança 0.1.29 traz 43 pares TypeScript/JavaScript, inclusive bootstrap em `scripts/.agents/`. `package.json` delega à infraestrutura de estado, documentação, filtros, Git, validação, atualização e publicação. Cenários e workflows recebidos não constituem compilação ou release do Batocera. O manifesto de atualização cobre 219 hashes e o pacote recebido totaliza 222 arquivos. `agent:state request` falhou com EISDIR ao tentar criar link físico no exFAT. A captura documental íntegra foi conferida no commit `c1ee82a2e2`. `update:agents --check` terminou com erro do runtime da release, sem atualização aplicada. Não houve alteração do núcleo recebido.

## Aceite da fase seguinte

Priorizar a proteção de gravações, a identificação da versão instalada e os testes de FBNeo e Windows. Depois, reconciliar mídia, datas, traduções, controles de integridade e exportações. A inspeção estática não executou emuladores, decodificação integral, conversões, reparos ou ajustes de configuração. A [FT-002](../../fronts/FT-002.ia) depende de autorização posterior.

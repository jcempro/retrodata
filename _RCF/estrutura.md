<!-- JeanCarloEM · https://github.com/jcempro/retrodata · MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso e distribuição sob os termos da licença, sem garantia. Referência RCF.md. -->
# Estrutura e preservação

## Fronteiras

A raiz Git contém administração, documentos e uma seleção de dados. O destino lógico é a [área de usuário do Batocera](https://wiki.batocera.org/batocera.linux_architecture), conhecida como `share` e montada como `/userdata`. A árvore de trabalho não comprova a presença do sistema operacional, de uma versão instalada ou de um dispositivo conectado.

| Classe | Identificação | Responsabilidade |
| --- | --- | --- |
| Integração própria | `roms/NormalizaNomesROMs.ps1`, `roms/bindBRs.ps1` e lançadores locais identificados | Manutenção, segurança, testes e documentação do comportamento |
| Configuração e dados estruturados | `system/batocera.conf`, coleções, `gamelist.xml`, `brs.json`, CSV, TXT, controles de hash | Preservação de formato e significado, reconciliação com o consumidor |
| Ativos | Jogos, discos, arquivos auxiliares, BIOS, músicas, fotos, artes, vídeos, manuais | Inventário e associação sem programação do conteúdo |
| Apresentação | `themes/`, `shaders/`, `splash/` e recursos associados | Seleção e compatibilidade com a versão, resolução e hardware |
| Terceiros | `roms/utilitários-conversor/`, distribuições de jogos, bibliotecas, instaladores e scripts internos | Uso autorizado e isolado, sem assumir manutenção |
| Administração | Git, governança recebida, estado, documentação, Ruff e Prettier | Apoio ao mantenedor, fora do ambiente de execução |

**E01.** A classificação DEVE combinar proprietário, finalidade, consumidor e rastreamento. Extensão executável dentro de um jogo NÃO DEVE conferir autoria local. Um lançador ignorado usado pelo catálogo DEVE entrar na análise de dependências. [PENDENTE-CODIGO]

**E02.** A instalação DEVE selecionar por destino os dados de `roms/<sistema>/`, `bios/`, `system/`, `music/` e apresentação. Ferramentas de preparação, caches, credenciais, backups, metadados Git, sincronização, relatórios e governança NÃO DEVEM entrar no conjunto implantado. A implantação NÃO DEVE espelhar exclusões sobre saves, configurações pessoais ou outros dados externos ao lote. [PENDENTE-CODIGO]

**E03.** `media/musics/` e `media/videos/` são acervos locais. A reprodução no menu DEVE usar [música do EmulationStation](https://wiki.batocera.org/emulationstation:music) em `music/` ou subpasta identificada pelo tema, com formato suportado no alvo. Cada faixa de jogo, vídeo de catálogo ou abertura DEVE ter consumidor explícito. O teste distingue áudio do menu, de abertura e do jogo. [PENDENTE-CODIGO]

## Transação de manutenção

**E04.** A leitura DEVE produzir, por caminho relativo com caixa original, classe, sistema, tamanho, estado Git, origem conhecida, referências e situação de acesso. Comparação de conteúdo DEVE usar SHA-256 completo dos bytes, reutilizando cálculo apenas enquanto a entrada permanecer estável. Listagem parcial, erro de acesso, link externo, colisão de caixa ou sincronização concorrente DEVE suspender a mutação dependente. [PENDENTE-CODIGO]

**E05.** Antes de aplicar um lote, o plano DEVE distinguir criação, associação, deslocamento, substituição e remoção, com motivo, caminho anterior e futuro, dependentes, conflito e forma de desfazer. A cópia de segurança DEVE ser verificada e abranger ignorados e dados de usuário afetados. O Git sozinho só recupera o versionado. [PENDENTE-CODIGO]

**E06.** A operação DEVE interromper escritores concorrentes, confirmar que as fontes continuam iguais, preparar saídas sem sobrescrever originais, validar conteúdo e referências e só então efetivar a troca. Falha DEVE restaurar arquivos e referências do lote, reter evidência de recuperação incompleta e impedir sucesso parcial. A segunda aplicação sobre as mesmas entradas DEVE produzir zero mudanças. [PENDENTE-CODIGO]

**E07.** Identidade binária NÃO DEVE autorizar supressão de caminhos exigidos por sistemas, clones, discos, versões, coleções ou consumidores diferentes. Exclusão exige autorização específica, equivalência comprovada, sobrevivente funcional e zero dependência não resolvida. Ausência em um XML ou arquivo de hash isolado NÃO DEVE bastar. [PENDENTE-CODIGO]

**E08.** O controle de versão DEVE comparar índice, alterações locais e ignorados antes e depois, selecionar caminhos explícitos e revisar o conteúdo preparado. Mudança preexistente fora do lote DEVE permanecer intacta. Inclusão de ativos exige finalidade e permissão de distribuição confirmadas. A licença do repositório não comprova esses direitos. [PENDENTE-CODIGO]

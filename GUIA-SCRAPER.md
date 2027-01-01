<!-- JeanCarloEM · https://github.com/jcempro/retrodata · MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia. Referência RCF.md. -->
# Como completar as capas dos jogos pelo Windows

O **scraper** é o programa que procura imagens dos seus jogos na coleção [Libretro](https://github.com/libretro-thumbnails/libretro-thumbnails). Ele lê a lista de jogos de cada console, chamada `gamelist.xml`. Por padrão, procura capas que faltam. Também pode propor correções de região ou de nome do menu quando houver dados suficientes.

**Comece pelo Nintendo 64 e simule.** Assim você vê o que aconteceria com uma única pasta antes de mudar a biblioteca.

Para organizar jogos por gênero e número de jogadores, use as opções **6** e **7** do mesmo menu. Veja o [guia das coleções](GUIA-COLECOES.md).

## 1. Abrir e fazer a primeira simulação

1. Abra a pasta do projeto no Explorador de Arquivos. Você deve ver as pastas `roms`, `scripts` e `config` lado a lado. Mantenha a estrutura como está.
2. Conecte o computador à internet. Entre em `scripts` e dê dois cliques em **[Scraper.cmd](scripts/Scraper.cmd)**. Se o Windows ocultar as extensões, escolha o arquivo **Scraper** do tipo *Script de Comando do Windows*.
3. Aguarde o menu. Na primeira vez o programa prepara o Python e os componentes de uso privado. Pode demorar alguns minutos. Nas próximas vezes ele verifica a instalação e reutiliza o que já está pronto.
4. Digite **1** e pressione **Enter** para simular. Na pergunta seguinte, escolha o número ao lado de **n64** e pressione **Enter**. Na configuração inicial também é **1**. O número **0** nessa segunda pergunta seleciona todos os consoles configurados.
5. Quando o processamento terminar, volte à pasta do projeto. Abra `.retrodata-local` e dê dois cliques em **`scraper-n64.txt`**. Use o Bloco de Notas. Se a pasta estiver oculta, digite o nome dela na barra de endereço depois do caminho do projeto.

A simulação grava dados temporários e relatórios locais. Os jogos, as imagens em uso e a lista do console ficam intactos. A coleta consulta endereços públicos de imagens e índices. Os arquivos dos jogos permanecem no computador.

## 2. Entender o resultado

Confira a primeira linha do relatório e a data de modificação do arquivo. Cada execução concluída atualiza o relatório daquele console.

| O que aparece | Como interpretar |
|---|---|
| Simulação | Você está vendo uma prévia. |
| Aplicação | O programa executou o lote. Confira o total de operações. |
| capa e um caminho em `media/image` | Mostra qual imagem será associada ao jogo. |
| nome manter e região us | O nome continua igual. A edição foi identificada como americana. |
| Sem correspondência segura | O programa pulou aquele campo. O jogo continua disponível. |
| Operações em arquivos | É a quantidade de arquivos afetados. Dez capas novas podem gerar 21 operações quando há dez imagens, dez arquivos de conferência e uma lista atualizada. |

A sigla **BR** no título pode indicar uma tradução. Um jogo traduzido para português pode ter sido lançado originalmente nos Estados Unidos ou no Japão. Por isso o programa trata idioma e mercado separadamente.

## 3. Aplicar e guardar a possibilidade de voltar atrás

1. Guarde uma cópia da biblioteca em outro disco. Feche o menu do Batocera, chamado EmulationStation, se ele estiver usando esses arquivos. Pause também sincronizadores e outros programas de capas.
2. Abra **Scraper.cmd** novamente. Digite **2**, pressione **Enter** e selecione o mesmo console da simulação.
3. Aguarde a conclusão. Quando aparecer **Backup**, anote o código de 32 caracteres no fim do caminho, junto com a data e o console. Um lote com alterações tem sua própria reserva. Se escolher vários consoles, guarde todos os códigos.
4. Confira o relatório atualizado. Simule de novo. Os campos já preenchidos ficam preservados. Se houver mais imagens do que o limite de 30 por console, a próxima rodada pode mostrar outro lote.

O programa compara o conteúdo das imagens dentro do mesmo console, inclusive entre subpastas. Se encontrar o mesmo arquivo, aproveita o existente. Uma imagem nova recebe nome padronizado e um arquivo pequeno terminado em `.sha256`, usado para conferir a integridade. **Mantenha os dois juntos.** O processo preserva as imagens antigas e os arquivos dos jogos.

### Como desfazer

Feche os programas que usam a biblioteca. Abra **Scraper.cmd**, escolha **4**, cole apenas o código do lote e pressione **Enter**. Confira o número de operações. Para confirmar, digite **RESTAURAR** em maiúsculas e pressione **Enter**. Se houver vários lotes do mesmo console, comece pelo mais recente.

A restauração cobre o catálogo e as mídias do lote local. Se algum arquivo mudou depois, o programa pode bloquear a restauração para preservar essa edição. Guarde a mensagem e os arquivos. A reserva fica em `.retrodata-local` no mesmo disco e depende dessa pasta. Uma cópia que já foi transferida ao mini PC precisa ser atualizada separadamente.

## 4. Deixar a busca automática ligada

Escolha **3** e o console. **Essa opção já aplica um lote ao iniciar.** Deixe a janela aberta somente enquanto quiser aplicar mudanças automáticas. A cada três minutos, na configuração inicial, o programa verifica a lista de jogos e as preferências. Quando identifica mudança, espera cinco segundos e confere novamente antes de agir. Para encerrar, pressione **Ctrl+C** entre os ciclos.

- Copiar apenas o arquivo de um jogo pode deixar a lista inalterada. Primeiro atualize o catálogo do console e feche o programa que o editou.
- Para acompanhar mudanças em jogos de arcade e conferir imagens trazidas por outro programa, use [Monitorar.cmd](scripts/Monitorar.cmd). Essa janela tem outra função. Ela faz a triagem das imagens externas e mantém o instalador de arcade atualizado. [Veja como usar o monitor](MANUTENCAO.md#monitor-local-e-gatilhos).
- As janelas funcionam enquanto abertas. Reiniciar o Windows encerra a automação.

## 5. Escolher consoles e imagens

A configuração inicial atende **Nintendo 64, Nintendo, Super Nintendo, Mega Drive, PlayStation e PlayStation 2**. Você pode selecionar um deles pelo menu sem editar arquivo algum.

Para buscar também cenas dos jogos, feche a automação, guarde uma cópia de [config/scraper.json](config/scraper.json) e abra o original no Bloco de Notas. Substitua o trecho que começa em `"campos"` e termina na vírgula após o colchete por esta linha.

```json
"campos": ["thumbnail", "image"],
```

Salve, abra o programa e simule novamente. **thumbnail** significa capa e **image** significa cena do jogo. O tema da TV decide qual delas exibir. Para voltar à configuração inicial, recoloque `"campos": ["thumbnail"],` no mesmo ponto. Isso muda as buscas futuras. [Preferências de região e correções por jogo](MANUTENCAO.md#scraper-integrado).

## 6. Levar o resultado ao Batocera 44

Para um SSD dedicado ao mini PC, recomendo manter a partição de dados em **ext4** e transferir os arquivos pela rede. O Windows acessa a pasta compartilhada sem precisar ler diretamente o disco Linux. O scraper funciona também na cópia de trabalho em exFAT. **Você pode usar o programa sem formatar o SSD.** [Orientações do Batocera sobre transferência de jogos](https://wiki.batocera.org/add_games_bios).

1. Ligue o mini PC e conecte os dois computadores à mesma rede. No Explorador do Windows, digite `\\BATOCERA\share\roms` na barra de endereço. Se o nome falhar, substitua BATOCERA pelo endereço IP mostrado nas configurações de rede do mini PC.
2. Confira se o console no mini PC contém os mesmos jogos com os mesmos nomes e pastas. Salve uma cópia da lista da TV antes de transferir. Se ela tiver favoritos, jogos ou progresso de catálogo mais recentes, preserve essa versão e concilie as diferenças primeiro.
3. Com o EmulationStation fechado para evitar que ele grave por cima, copie os arquivos novos de `roms\n64\media` para a mesma estrutura em `n64\media` no compartilhamento. Inclua os arquivos de conferência. Copie `gamelist.xml` por último. Mantenha `.retrodata-local` apenas no computador de trabalho.
4. Abra o EmulationStation novamente ou reinicie o Batocera. Confira uma capa conhecida no menu do console. Se necessário, use **Atualizar lista de jogos** nas configurações de jogos.

## Se algo der errado

| Situação | O que fazer |
|---|---|
| O menu demora ou a instalação parou | Confira internet e espaço livre. Abra o programa de novo. Se o menu aparecer, escolha **5** para validar a instalação. |
| O programa informa que o monitor está ocupado | Espere a outra janela terminar a rodada e tente novamente. |
| O relatório mostra zero operações | Confira se já há capas, se escolheu o console certo e se há entradas sem correspondência. |
| A imagem não aparece na TV | Confira a pasta, as maiúsculas e minúsculas e a imagem escolhida pelo tema. Abra a imagem no computador e compare o caminho com o relatório. |
| Uma configuração foi recusada | Restaure a cópia do arquivo de preferências, salve e simule novamente. |

Para sair do menu inicial, escolha **0**. Para investigar um problema, guarde a mensagem da janela e os dois relatórios do console, com finais `.txt` e `.json`.

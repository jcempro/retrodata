<!-- JeanCarloEM · https://github.com/jcempro/retrodata · MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia. Referência RCF.md. -->
# Encontrar jogos por gênero e número de jogadores

Uma coleção é uma lista de atalhos. O mesmo jogo pode aparecer em várias listas e continuar ocupando espaço uma única vez no SSD.

| O que você quer jogar | Coleção para escolher |
|---|---|
| Briga de rua, também chamada de brawler | `genero-beat-em-up` |
| Duas pessoas ajudando uma à outra | `coop-2x` |
| Quatro pessoas em equipe | `coop-4x` |
| Duas pessoas disputando uma partida | `versus-2x` |
| Quatro pessoas em disputa | `versus-4x` |
| Jogos com opção de cooperar ou competir | `coop-e-versus` |
| Jogar por turnos, passando a vez | `jogadores-alternados` |

**O número conta pessoas na partida.** Se há quatro amigos no sofá, procure 4x. Um jogo que aceita de duas a quatro pessoas pode aparecer em 2x, 3x e 4x. Um jogo com somente duplas e quartetos pode entrar em 2x e 4x sem entrar em 3x. Os limites são locais. Alguns consoles exigem um adaptador de controles, chamado *multitap*, ou ajuste equivalente no emulador.

Em [TowerFall Ascension](https://store.steampowered.com/app/251470/), duas pessoas podem cooperar na aventura e até quatro podem competir. Em [Shredder’s Revenge](https://store.steampowered.com/app/1361510/), até seis pessoas jogam juntas. Os títulos com dois modos aparecem também nas duas listas gerais, `coop` e `versus`.

## Exibir as listas na TV

1. Se o mini PC já usa os arquivos atualizados deste projeto, pule para a etapa 4. Para transferir pelo Windows, conecte os aparelhos à mesma rede e abra a [pasta das coleções](system/configs/emulationstation/collections).
2. No Explorador de Arquivos, abra outra janela e digite `\\BATOCERA\share\system\configs\emulationstation\collections`. Se necessário, troque BATOCERA pelo IP mostrado nas configurações de rede do aparelho. Guarde uma cópia das listas existentes antes de transferir.
3. Com o EmulationStation fechado, copie os arquivos `custom-*.cfg` desejados. Por exemplo, para quatro pessoas em equipe, basta `custom-coop-4x.cfg`. Se já existir uma lista pessoal com esse nome, preserve-a e use outro nome para a cópia. Os jogos precisam estar nas mesmas pastas e com as mesmas letras maiúsculas e minúsculas. O arquivo `retrodata.json` serve ao computador que gera as listas.
4. Abra novamente o EmulationStation ou reinicie o Batocera. No menu principal, abra **Configurações de coleções de jogos** e depois **Coleções de jogos personalizadas**. Marque as listas desejadas e volte ao menu. Os nomes podem variar conforme a tradução.
5. Procure as listas ao lado dos consoles ou dentro de **Coleções**, conforme o tema. Para conferir, procure TowerFall em `coop-2x` e `versus-4x`. Se uma lista estiver vazia, confira primeiro se o jogo aparece no console de origem e se o arquivo existe no caminho indicado na lista.

O Batocera pode ocultar jogos conforme os filtros do usuário. A coleção também não corrige problemas de inicialização. Um título pode ter classificação conhecida mesmo com uma pendência de emulação ou segurança.

### Jogos fora dos catálogos nesta revisão

[Choplifter III](https://www.mobygames.com/game/17678/choplifter-iii-rescue-survive/) entrou em ação e tiro por uma referência ao arquivo de SNES `.smc`. O conteúdo descompactado do `.7z` é idêntico. As duas versões foram preservadas. Se o menu estiver configurado para exibir somente jogos cadastrados no XML, esse título poderá ficar oculto.

Três pastas de Windows ainda não têm um arquivo de abertura `.pc` nem uma entrada no catálogo. A classificação abaixo serve para o cadastro futuro. As coleções da TV só apontam para jogos com caminho utilizável.

| Jogo | Gênero | Modos locais da edição |
|---|---|---|
| [Blur](https://www.mobygames.com/game/46700/blur/specs/) | Corrida | Versus até 4 |
| [Scott Pilgrim EX](https://store.steampowered.com/app/2640950/) | Beat 'em up | Coop até 4 |
| [Shovel Knight Treasure Trove](https://store.steampowered.com/app/250760/) | Ação e plataforma | Coop 2 na campanha de Shovel of Hope, Versus até 4 em Showdown |

## Atualizar no Windows

1. Atualize a lista de jogos do sistema, o arquivo `gamelist.xml`. Feche programas que estejam alterando a biblioteca.
2. Abra [Scraper.cmd](scripts/Scraper.cmd) e escolha **6** para simular. O programa confere todos os sistemas, inclusive arcade e Windows. Aguarde a leitura dos arquivos de arcade.
3. Confira `.retrodata-local\colecoes.csv` em uma planilha. O separador é ponto e vírgula. A coluna **Base** mostra de onde veio a classificação. **Observações** identifica dúvidas e divergências. Uma célula vazia significa que a lista não recebeu aquele jogo. O valor **sim** indica modo conhecido com quantidade ainda em análise.
4. Feche a planilha. Abra o programa e escolha **7** para aplicar. Anote o código de 32 caracteres após **Backup**. Se nada tiver mudado, o programa mantém os arquivos e dispensa uma nova reserva.
5. Para desfazer no computador, escolha **4**, cole o código do lote, confira a quantidade de operações e escreva **RESTAURAR**. Se já tiver enviado as listas à TV, restaure também a cópia guardada no mini PC.

O programa bloqueia a gravação quando encontra uma alteração manual em um arquivo administrado. Guarde suas escolhas em uma coleção com outro nome. Evite modificar o índice de controle.

## Como a classificação é decidida

O script lê os gêneros de cada catálogo e reúne nomes equivalentes. O acervo mantém as descrições originais. Para arcade, compara o conteúdo do arquivo com o mapa local de variantes e consulta uma seleção do [NPlayers 0.278](https://nplayers.arcadebelgium.be/). Essa fonte distingue partidas simultâneas e alternadas. A identificação de Coop ou Versus vem do modo, de gênero explícito ou da curadoria por jogo. Uma indicação de dois controles, sozinha, é insuficiente.

No relatório, **indício nominal** e **indício por jogo de referência** sinalizam identificação menos segura da alternância. A curadoria pode ser revista em [config/colecoes.json](config/colecoes.json). Para cadastrar uma exceção, use em `edicoes` o caminho exato da coluna Jogo, o atributo `id` do XML como texto, os números permitidos em `coop` e `versus` e a fonte. Use uma lista vazia para o modo ausente. Exemplo fictício de valor para uma edição.

```json
{"id":"123","coop":[2],"versus":[2,4],"fonte":"Manual da edição, página 7"}
```

Para automatizar em outra ferramenta, execute `python -B -X utf8 scripts/colecoes.py` na raiz para simular. Acrescente `--aplicar` para publicar após a atualização dos catálogos. Essa execução usa a biblioteca padrão de Python 3.12 ou superior e funciona offline.

[Configurações de coleções no Batocera](https://wiki.batocera.org/game_collection_settings) · [Código de leitura das listas](https://github.com/batocera-linux/batocera-emulationstation/blob/master/es-app/src/CollectionSystemManager.cpp). Os dados de jogadores em [jogadores-arcade.json](config/jogadores-arcade.json) são um recorte de NPlayers, Made Of Dreams, 2025, distribuído sob [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).

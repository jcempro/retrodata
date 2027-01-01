<!-- JeanCarloEM · https://github.com/jcempro/retrodata · MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia. Referência RCF.md. -->

# Manual dos scripts e bibliotecas do acervo

## Qual programa abrir

| Minha tarefa | Abra no Windows | Resultado |
|---|---|---|
| Instalar ou atualizar o diagnóstico no mini PC | [Instalar.cmd](scripts/Instalar.cmd) | Atualiza o pacote se necessário, ativa o serviço, executa o teste e recolhe o log |
| Trazer apenas o relatório já existente | [Diagnostico.cmd](scripts/Diagnostico.cmd) | Copia o último JSON do SHARE |
| Buscar caixas 3D sem senha | [Scraper.cmd](scripts/Scraper.cmd) → **1** | Tenta as coleções 3D públicas, depois as miniaturas do Libretro |
| Incluir o ScreenScraper | **Scraper.cmd** → **8** → **1** | Recebe as credenciais na janela, prioriza as caixas 3D da API e mantém as fontes públicas |
| Aplicar a coleta ou repeti-la automaticamente | **Scraper.cmd** → **2** ou **3** | Publica com reserva. A opção 3 aplica já na primeira rodada |
| Desfazer um lote local | **Scraper.cmd** → **4** | Confere a reserva e pede o código do lote |
| Conferir ou criar listas de gênero, Coop e Versus | **Scraper.cmd** → **6** ou **7** | Simula ou aplica as coleções, respectivamente |
| Vigiar mudanças em arcade e nas mídias recebidas | [Monitorar.cmd](scripts/Monitorar.cmd) | Inicia com aplicação habilitada. Atualiza rotas e instalador local, faz triagem das entradas |

Leia conforme a tarefa o [guia de homologação](GUIA-HOMOLOGACAO.md), o [guia do scraper](GUIA-SCRAPER.md) e o [guia das coleções](GUIA-COLECOES.md). O monitor do arcade trabalha localmente. Depois de uma alteração, rode **Instalar.cmd** para enviar o pacote. Jogos, BIOS, saves, imagens e listas precisam estar disponíveis na biblioteca do aparelho. O instalador de diagnóstico não sincroniza a biblioteca inteira.

## Antes de executar comandos

1. No Explorador do Windows, abra a pasta que contém `scripts`, `config` e `roms`. Clique na barra de endereço, digite `powershell` e pressione Enter.
2. Nos exemplos das tabelas, escreva `python -B -X utf8 scripts/` antes do nome do arquivo Python. Para arquivos CMD, use o atalho diretamente. Os módulos internos são carregados por outro programa.
3. Comece com um sistema e sem `--aplicar`. Confira o plano e faça uma cópia de segurança em outro disco. Feche jogos, coletores e outros editores da mesma biblioteca. Para interromper um monitor, use **Ctrl+C** entre os ciclos.
4. Guarde os códigos de reserva. A pasta `.retrodata-local` do PC contém ambientes, cache, relatórios e cópias necessárias para reverter lotes. As reservas do mini PC ficam em `/userdata/system/.retrodata-tv`. Não publique essas pastas.

Exemplo de conferência local do Nintendo 64, seguido de um resumo da instalação preparada para a TV.

```powershell
python -B -X utf8 scripts/acervo.py --sistema n64 --completar --midias --relatorio
python -B -X utf8 scripts/verificar_44.py
```

## Catálogos, controles e restauração no PC

| Arquivo em scripts | Como usar e configurar |
|---|---|
| `acervo.py` | `--sistema nes` limita o escopo. `--completar` concilia metadados. `--midias` compara conteúdo. `--inventario` inclui imagens sem vínculo. `--formatos` confere PNG e JPEG. `--recolher` planeja reservar redundâncias livres. `--relatorio` salva o detalhe. `--aplicar` efetiva o plano com reserva. |
| `catalogo.py` | Módulo interno de leitura do XML, edição de campos e identidade. Usa os catálogos e as informações confirmadas de [fontes.json](config/fontes.json). |
| `consultar_steam.py` e `fontes_abertas.py` | Módulos de datas acionados por `acervo.py --consultar-steam` ou `--consultar-wikidata`. Requerem internet e identificadores válidos. O fluxo de conferência está em [Manutenção](MANUTENCAO.md#de-onde-vêm-os-dados). |
| `midias.py` | Módulo que identifica formatos e compara arquivos por conteúdo dentro de cada sistema. Dá preferência às cópias em uso. |
| `controles.py` | `--detalhes` mostra arquivos de verificação de integridade. Aqui, controle significa arquivo de hash. `--aplicar` reconcilia os casos comprovados. |
| `revisao.py` | Sem argumentos, emite uma linha JSON por pendência para análise humana ou LocalWorker. Nenhum envio automático. |
| `restaurar.py` | Use `restaurar.py CODIGO` para simular. Acrescente `--aplicar` para restaurar. Substitua CODIGO pelo identificador da reserva local, começando pelo lote mais recente. |
| `colecoes.py` | Sem argumentos mostra o plano. `--aplicar` grava listas gerenciadas. Regras em [colecoes.json](config/colecoes.json) e [jogadores-arcade.json](config/jogadores-arcade.json). O índice gerado em `collections/retrodata.json` protege as listas. |

Em PowerShell 7, abra a pasta `roms` antes de executar `.\bindBRs.ps1 -VerifyOnly` para verificar o índice BR ou `.\NormalizaNomesROMs.ps1 -VerifyOnly -Sistemas nes` para conferir nomes de cartuchos. A correção física com `-Fix` exige revisão prévia dos alvos. Consulte as [regras de nomes](MANUTENCAO.md#nomes-físicos-dos-cartuchos).

## Scraper e importação de mídias

| Arquivo em scripts | Uso |
|---|---|
| `Scraper.cmd` e `Scraper.ps1` | Atalho e preparação do interpretador no Windows. A opção **5** ou `.\scripts\Scraper.cmd --preparar` confere o ambiente. |
| `scraper.py` | Prepara as bibliotecas privadas e abre o menu com `--menu`. O atalho repassa `--sistema n64`, `--atualizar` para renovar o índice, `--aplicar` para publicar e `--observar --aplicar` para acompanhar mudanças. |
| `coleta.py` | Módulo de execução chamado pelo lançador. Usa [scraper.json](config/scraper.json) para sistemas, mercados, fontes, papéis, limite, cache, intervalo e exceções. `--organizar-cartuchos` é um modo separado para um sistema de cartucho. |
| `screenscraper.py` | Consulta a API2, compara ID e plataforma, seleciona o mercado e tenta caixa 3D antes da 2D. A [opção 8](GUIA-SCRAPER.md#onde-digitar-usuário-e-senha) recebe os dados privados. |
| `caixas3d.py` | Busca caixas no Justme488 e no xlenore. Mantém índices conferidos em `.retrodata-local/caixas3d`. Ativo por padrão em [scraper.json](config/scraper.json) com `caixas3d_publicas`. Consulte [como funciona](GUIA-SCRAPER.md#caixas-3d-sem-senha). |
| `entrada.py` | `--sistema n64` compara a pasta de entrada. `--manifesto` simula associações. Só use `--manifesto --aplicar` após conferir o resultado. Veja o [modelo do manifesto](MANUTENCAO.md#integração-por-manifesto-de-scraper). |

Confira `.retrodata-local/scraper-<sistema>.txt`. O JSON correspondente contém o plano e os hashes. Quando uma caixa atende a dois campos, ambos podem apontar para o mesmo caminho. Isso evita duplicar a imagem. Uma lista de jogos sem correspondência indica que faltaram evidências ou mídias válidas.

## Arcade, PlayStation e Windows

| Arquivo em scripts | Uso |
|---|---|
| `automatizar.py` | Sem argumentos simula. `--aplicar` processa uma vez. `--forcar` solicita revalidação. `--observar --aplicar` monitora. `--intervalo 90` e `--estabilizar 5` são tempos em segundos, com mínimos de 15 e 1. |
| `arcade.py` | `--testar` lê os arquivos de arcade, `--jsonl` detalha por linha, `--baixar` obtém referências públicas. `--rotas --recompor` confere alternativas. Acrescentar `--publicar` grava o mapa. `--pacote` é usado sozinho para gerar o instalador com o mapa já publicado. |
| `recompor.py` | Módulo de conversões temporárias do arcade. Usa [arcade-opcionais-44.json](config/arcade-opcionais-44.json). O [fragmento de compilação](config/arcade-44.local.common) é opcional e não instala núcleos no SSD. |
| `saldo_arcade.py` | Confere as pendências. `--exportar` grava o CSV. [Recuperar somente as pendências](MANUTENCAO.md#como-recuperar-apenas-as-pendências) com `--regularizar` mantém as rotas já aprovadas. |
| `psx_ccd.py` | Confere o conjunto CCD, IMG e SUB. `--preparar` gera uma cópia separada com hashes, sem publicar o jogo. |
| `verificar_44.py` | Sem argumentos mostra a auditoria local. `--detalhes` amplia o relatório. Usa [bios-44.json](config/bios-44.json) para as comparações de BIOS. |
| `windows_pc.py` | `--detalhes --excluir-id 81459` verifica os vínculos do Windows mantendo a suspensão. `--iniciar-vazios` grava mapas vazios preexistentes com reserva. Divergências devem ser investigadas. |

## Diagnóstico e operação no mini PC

| Arquivo | Como é usado |
|---|---|
| `scripts/Instalar.cmd` e `implantar.py` | Montam o pacote, autenticam por SSH e recolhem o resultado. Opções `--host`, `--interativo` e `--somente-ssh`. Veja o [passo a passo](GUIA-HOMOLOGACAO.md). |
| `scripts/alvo_44.py` | Etapa interna enviada pelo canal SSH. Confere o alvo, reserva os arquivos anteriores, atualiza o serviço e verifica a execução completa. Não é um comando para abrir por conta própria. |
| `scripts/Diagnostico.cmd` e `diagnostico.py` | Leem o último JSON pelo SHARE. `--origem` aceita uma cópia local ou caminho de rede. O arquivo conferido fica em `.retrodata-local/batocera44/diagnostico.json`. |
| `perfil_tv.py` | Entrada do pacote `retrodata44.pyz`. Sem ação, inspeciona. `--aplicar` instala o perfil e a integração arcade, `--leve` dispensa filtros, `--restaurar ID` reverte a reserva do aparelho. |
| `homologar_44.py` | Executado com `--homologar`. Opções `--rapido` para a inicialização ou `--corrigir` para ajustes conhecidos. `--instalar-servico` acompanha a correção manual. O instalador do Windows habilita o serviço sem precisar aplicar o perfil. |
| `homologar_windows.py` | Diagnóstico específico de Windows também chamado pelo teste completo. Use `--stdout` para ver o resultado no terminal. |
| `retrodata_arcade.py` | Ponte do menu para o núcleo escolhido por hash. `--verificar` simula as rotas. Confira [Arcade por conteúdo](MANUTENCAO.md#arcade-por-conteúdo). |
| `retrodata_windows.py` | Ponte configurada na sobreposição do EmulationStation. `--verificar` confere a instalação. A entrada `.pc` identifica o executável e o arquivo `.sha256.json` registra integridade. |
| `roms/windows/windows.launcher.sh` | Lançador Bash chamado pelas entradas `.pc`. Usa Wine, prefixo, configurações locais e opções de compatibilidade. Confira o [procedimento Windows](MANUTENCAO.md#ativação-no-batocera-44) antes de mudar permissões ou dependências. |

Os cinco módulos Python do aparelho ficam em `system/configs/emulationstation`. O instalador integra os módulos de diagnóstico ao pacote. As sobreposições `es_systems_retrodata.cfg` e `es_systems_retrodata_arcade.cfg` pertencem à ativação dos jogos.

## Conferir o que vai para o Git

O Git guarda as ferramentas, as configurações portáveis e as listas. Em uma cópia nova, os catálogos apontam para arquivos que você precisa disponibilizar localmente. Os jogos, as BIOS, as músicas, os vídeos e as credenciais ficam fora. As imagens já versionadas permanecem. O scraper guarda novos downloads no acervo local.

Se você só usa o Batocera, pode pular esta seção. Para contribuir pelo Windows, abra o PowerShell na pasta do projeto com Git e Python 3.10 ou superior disponíveis. Execute uma vez em cada clone de confiança.

```powershell
git config --get core.hooksPath
python -I -B .githooks/conferir.py
```

Se o primeiro comando mostrar outra pasta, preserve a configuração existente e integre a conferência ao gancho usado pela equipe. Se a saída estiver vazia e a conferência passar, ative a verificação automática nesta cópia.

```powershell
git config --local core.hooksPath .githooks
git hook run pre-commit
```

Antes de cada commit, o Git executa [a conferência](.githooks/conferir.py). Ela lê o índice, ou seja, a seleção preparada para o commit. Confira a seleção com `git diff --cached --name-status`. Se faltar um arquivo do projeto, revise o caminho e adicione só esse arquivo com `git add -- "caminho"`. Para retirar uma inclusão indevida da seleção sem apagar o original, use `git restore --staged -- "caminho"`. Repita a conferência.

As coleções “Boa história”, “Fliperamas” e “Tem campanha” são manuais. As demais coleções geradas têm seu conteúdo conferido pelo índice `retrodata.json`. Ao atualizar uma lista gerada, prepare também o índice correspondente. No Windows, mantenha juntos o encaminhador `.pc` e seu mapa `.sha256.json`. A conferência compara o hash do encaminhador e a estrutura do mapa sem abrir o jogo. Para conferir o executável local, use o diagnóstico do Windows. Mapas vazios, cópias antigas e o mapa com leitura suspensa ficam de fora.

Em `roms`, só são admitidos os caminhos previstos para arquivos do projeto. Para incorporar uma nova plataforma ou tipo de recurso, ajuste a lista em `.gitignore` e em `.githooks/conferir.py`, confira com `git check-ignore -v --no-index -- "caminho"` e teste uma inclusão válida e uma indevida. A conferência é local. Um clone novo precisa da ativação acima.

Dois utilitários antigos foram preservados para consulta. O [renomeador de Neo Geo](roms/fbneo/rename.neogeo.ps1) pode mudar nomes sem atualizar as referências do catálogo. Use apenas em cópia isolada, inclusive com `-WhatIf`, pois há teste de escrita. O [lançador de Broforce](roms/windows/Broforce%20%28BR%29/launch.sh) é avulso. O fluxo do Batocera continua usando o arquivo `.pc` e `windows.launcher.sh`.

## Bibliotecas e testes

| Componente | Função e configuração |
|---|---|
| Python, venv, pip e uv | O lançador procura Python 3.11 a 3.14. No Windows x64 pode preparar uma cópia portátil com uv. O venv separa os pacotes do projeto e o pip usa o cache ou o PyPI. Use a opção 5 para preparar ou conferir. |
| Scrapy 2.20.0 | Coleta índices e imagens do Libretro. Cache, limite e campos são definidos em `config/scraper.json`. |
| Pillow 13.0.0 | Verifica formato, dimensões e leitura dos pixels de imagens. Arquivos inválidos são recusados. |
| py7zr 1.1.5 | Lê o cartucho SNES em arquivos 7z para verificar região. O arcade e o CloneCD também usam o executável nativo 7-Zip. |
| Biblioteca padrão do Python | XML, JSON, HTTPS, hashes, arquivos temporários, compactação e execução de comandos. O pacote do Batocera usa o Python do próprio sistema. |
| Bash, PowerShell 7, OpenSSH e 7-Zip | Ferramentas externas de execução, não instaladas pelo coletor de imagens. Use Bash do Git no Windows e as ferramentas nativas no Linux. O OpenSSH é necessário para a instalação remota. |

As versões diretas são fixadas em `scripts/scraper.py`. As dependências indiretas são resolvidas pelo instalador. Para listar a cadeia instalada no Windows, execute `.\.retrodata-local\scrapy-env\Scripts\python.exe -m pip list`. Não altere manualmente os arquivos internos do ambiente.

A [conferência de Windows e WSL](MANUTENCAO.md#conferir-windows-e-wsl-com-a-mesma-suíte) usa `tests/validar_plataforma.py` e depois `--comparar`. Os arquivos `tests/test_*.py` são descobertos automaticamente. Para rodar uma parte, use `.\.retrodata-local\scrapy-env\Scripts\python.exe -B -m unittest discover -s tests -p test_implantar.py`. Troque o último nome por `test_screenscraper.py` para testar a API simulada ou `test_caixas3d.py` para validar as alternativas públicas sem acesso à rede.

O teste opcional `tests/ensaio_scraper.py` usa internet e o ambiente do scraper. Trabalha em cópia temporária de Nintendo 64 com jogos simulados, procura imagens reais e confere repetição e reversão. Requer imagens disponíveis para os campos vagos. Não use esse ensaio para comprovar o funcionamento da GPU ou da TV.

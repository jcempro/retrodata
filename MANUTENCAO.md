<!-- JeanCarloEM · https://github.com/jcempro/retrodata · MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso e distribuição sob os termos da licença, sem garantia. Referência RCF.md. -->
# Manutenção do acervo

Para manutenção geral, use Python 3.12, Git e PowerShell 7 na raiz. Para o [scraper integrado](#scraper-integrado), use o lançador automático. Execute os testes de coleta no ambiente privado que ele prepara. Feche o EmulationStation, scrapers e sincronizadores antes de aplicar alterações. Mantenha uma cópia externa do acervo. As reservas locais permitem desfazer trocas, mas compartilham o volume de origem.

O [manual de scripts e bibliotecas](GUIA-FERRAMENTAS.md) relaciona as entradas do Windows, os comandos do projeto, as bibliotecas e os testes. Para instalar ou atualizar o diagnóstico pela rede, siga o [guia de homologação](GUIA-HOMOLOGACAO.md).

## Monitor local e gatilhos

No Windows, abra [Monitorar.cmd](scripts/Monitorar.cmd) com Python disponível no PATH. Deixe a janela aberta enquanto copia ou organiza os arquivos. Use Ctrl+C para encerrar. O monitor fica em primeiro plano e não cria tarefas agendadas. A execução normal é offline. Prepare os catálogos conforme [Arcade por conteúdo](#arcade-por-conteúdo) se o cache estiver ausente.

| Objetivo | Comando na raiz |
| --- | --- |
| Consultar o plano sem gravar | `python -B -X utf8 scripts/automatizar.py` |
| Processar uma vez | `python -B -X utf8 scripts/automatizar.py --aplicar` |
| Observar a cada 90 segundos | `python -B -X utf8 scripts/automatizar.py --observar --aplicar` |
| Revalidar mesmo com tamanho e data iguais | `python -B -X utf8 scripts/automatizar.py --aplicar --forcar` |

Na primeira execução com aplicação, o monitor recompõe as rotas. As próximas leem metadados de ZIP, 7z, MVS, CP2 e CHD na raiz de `roms/fbneo`, das BIOS consultadas e das referências. Também comparam o conteúdo dos scripts, do catálogo, das configurações e das saídas. Mudanças de data ou tamanho disparam a auditoria, que confere os bytes reais. Uma troca que conserva os dois atributos em arquivos grandes requer `--forcar`. Mudou o código Python do monitor durante a execução? Reinicie a janela.

Antes de publicar, o monitor aguarda cinco segundos de estabilidade, revalida as entradas e recusa a perda de opções ou receitas. Uma trava do sistema operacional impede dois ciclos de gravação simultâneos. Erros de gravação capturados acionam a reversão das trocas já concluídas, sem sobrescrever edição concorrente. Depois de interrupção brusca, confira o plano e use `--forcar`. Em falha, a observação espaça as tentativas até 15 minutos com os parâmetros padrão. Ajuste `--intervalo` e `--estabilizar` em segundos. O mínimo é 15 e 1, respectivamente.

| Evento | Ação |
| --- | --- |
| Alteração do acervo de arcade, da ponte ou das referências | Revalidar, montar e conferir as rotas, atualizar o mapa, o relatório e o instalador |
| Alteração exclusiva do perfil de TV, da sobreposição ou do pacote | Recriar o instalador sem remontar os jogos |
| Recebimento em `.retrodata-local/entrada/<sistema>/media/` | Comparar conteúdo no sistema, simular o manifesto quando presente e salvar `.retrodata-local/triagem-<sistema>.json` |
| Queda para o comando nativo, falha ao iniciar ou saída diferente de zero no Batocera | Registrar ocorrência em `/userdata/system/.retrodata-arcade.json` |

A triagem não importa imagens nem modifica catálogos. Para efetivar um lote, siga a [integração por manifesto](#integração-por-manifesto-de-scraper). A lista de sistemas vem das pastas com `gamelist.xml`. Uma nova execução avulsa repete a triagem da entrada disponível. Com a janela aberta, o monitor memoriza os lotes conferidos e reage a mudanças na entrada, no manifesto ou no XML. Para reavaliar depois de mudar apenas imagens de destino, repita a execução avulsa.

Saída 0 indica ciclo concluído, 3 indica atualização de arcade prevista na simulação e 1 indica falha. A cobertura atual está em `.retrodata-local/rotas-44.json`. A contagem de jogos validados é independente do sucesso da atualização. O CSV das 504 entradas é um retrato com população fixa.

O instalador atualizado fica em `.retrodata-local/retrodata44.pyz`. Para ativar a ponte no aparelho, siga [Instalação e reversão](#instalação-e-reversão). O histórico guarda até 128 ocorrências distintas por nome, núcleo, retorno e avisos. É possível ter retorno zero com rota nativa. Isso só informa a saída do processo. A simulação com `--verificar` não alimenta o histórico. Uma falha ao gravar o diagnóstico não dispara nova partida.

## Diagnóstico central em SHARE

O [guia de homologação](GUIA-HOMOLOGACAO.md) descreve o teste completo, a instalação do serviço opcional e a leitura de `system/logs/retrodata/diagnostico.json` pelo Windows. Execute o pacote no aparelho com `--homologar`. O modo rápido é exclusivo para diagnóstico. O modo de correção requer `--corrigir`. A ativação do serviço usa a cópia em `/userdata/system/retrodata44.pyz`.

## Conferir Windows e WSL com a mesma suíte

Use esta verificação depois de alterar scripts, coleções, perfis ou configurações. Feche o monitor e o scraper antes de começar. Os dois ambientes precisam enxergar a mesma pasta. A rotina executa os testes em dados de ensaio e lê também os catálogos e as configurações reais. Ela não inicia os jogos.

1. Abra o PowerShell na raiz do projeto. Use Git Bash, PowerShell 7 e 7-Zip para Windows. A opção **5** de [Scraper.cmd](scripts/Scraper.cmd) prepara o Python privado do Windows.
2. No Ubuntu WSL, use Bash, Python 3.12 com venv, PowerShell 7 para Linux e 7-Zip nativo. Neste computador os binários privados já foram preparados em `.retrodata-local`. Em outra instalação disponibilize `pwsh` e `7zz` no PATH do Linux. O Python privado é preparado pelo lançador do scraper. A primeira instalação de dependências exige conexão.
3. Execute as linhas a seguir no PowerShell, uma de cada vez. Espere aparecer o resultado antes de passar à próxima. No WSL a leitura de muitos arquivos no disco compartilhado pode demorar vários minutos.

```powershell
.\.retrodata-local\scrapy-env\Scripts\python.exe -B -X utf8 tests/validar_plataforma.py
wsl.exe -d Ubuntu --exec python3 -I -B scripts/scraper.py --preparar
wsl.exe -d Ubuntu --exec .retrodata-local/scrapy-linux-cpython-312/bin/python -B -X utf8 tests/validar_plataforma.py
.\.retrodata-local\scrapy-env\Scripts\python.exe -B -X utf8 tests/validar_plataforma.py --comparar
```

Se o Ubuntu usar outra versão do Python, use na terceira linha o caminho informado pela segunda. O verificador procura os binários privados de Linux em `.retrodata-local/pwsh-linux/pwsh` e `.retrodata-local/7zip-linux/7zz`. Este último é a edição oficial Linux x64 26.07 e passa por conferência de SHA-256. O PowerShell para Linux serve às ferramentas de manutenção e aos testes de integração.

O resultado esperado é **Paridade confirmada**. Abra `.retrodata-local/testes-windows.json` e `.retrodata-local/testes-linux.json` para conferir casos, erros e testes ignorados. O comando retorna erro se faltar um caso, se houver falha ou teste ignorado, ou se a assinatura dos arquivos monitorados mudar. Depois de corrigir um problema, repita as duas execuções antes de comparar.

A suíte compara o código, os arquivos de configuração, as coleções e os catálogos. Verifica também a sintaxe Bash dos encaminhadores e usa arquivos sintéticos para testar conversão e restauração. O WSL usa o Linux do Ubuntu com a unidade do Windows montada. A validação de drivers, permissões da cópia instalada, núcleos, Wine, saída HDMI e controles continua no Batocera 44. O diagnóstico `scripts/verificar_44.py` é separado e pode registrar pendências do acervo mesmo com a suíte aprovada.

## Rotina offline

```powershell
python -B -X utf8 scripts/acervo.py --completar --midias --relatorio
python -B -X utf8 scripts/verificar_44.py
python -B -X utf8 -m unittest discover -s tests
```

O primeiro comando calcula o plano. `--relatorio` grava o detalhe em `.retrodata-local/relatorio-*.json`, mesmo em simulação. Sem essa opção, a simulação só imprime o resumo. `--sistema nes` restringe o lote e pode ser repetido. Por padrão entram as pastas com `gamelist.xml`. O segundo comando usa o [perfil do Batocera 44](config/bios-44.json) e retorna 3 quando há pendências. Acrescente `--detalhes` para ver caminhos. O verificador cobre os nove arquivos do perfil, assinaturas iniciais e destinos dos lançadores locais. A homologação dos emuladores é separada.

Para efetivar um plano revisado, repita as mesmas opções com `--aplicar`. O programa recalcula o lote. O exemplo abaixo restringe o lote a um sistema.

```powershell
python -B -X utf8 scripts/acervo.py --sistema nes --completar --midias --aplicar
python -B -X utf8 scripts/acervo.py --sistema nes --completar --midias
```

Confira o resultado esperado `Alterações previstas 0` e leia também os eventos de revisão. Sem alterações ainda pode haver dúvidas. Os scripts não solicitam credenciais, contexto de conversa, modelos ou serviços pagos.

## De onde vêm os dados

- Datas completas do XML passam pela validação do calendário. A conversão de `AAAA/MM/DD` mantém dia, mês e ano. Uma sentinela fica pendente se não houver evidência suficiente. Conteúdos estruturados e CDATA são preservados.
- `--completar` cruza o TXT local com sistema, caminho, título e ID disponível. Só insere elementos ausentes de desenvolvedor, editora, gênero e jogadores. Campos existentes continuam com o valor original. O CSV GameStick e o TXT seguem os arquivos encontrados e associações inequívocas. O histórico `*_export.csv` não é regenerado.
- Para uma data externa, associe em [fontes.json](config/fontes.json) o sistema, o ID local, o título exato e a URL `https://store.steampowered.com/app/APPID/`. Omita `data` até a primeira consulta. Um ID do catálogo não equivale ao AppID da loja. A consulta envia apenas o AppID e parâmetros públicos. Não há busca por semelhança.
- Execute `python -B -X utf8 scripts/acervo.py --sistema windows --consultar-steam`. Somente registros sem data geram consulta. Confira o resultado e acrescente `--aplicar` para guardar a evidência e atualizar fichas elegíveis no mesmo lote. Falha de rede ou data incompleta interrompe a aquisição. `python -B -X utf8 scripts/consultar_steam.py` reconfere pela rede as datas registradas. O acervo permanece utilizável sem conexão.
- Casos ambíguos ficam no relatório. Um revisor local pode avaliar só os casos pendentes. O programa não envia arquivos a um modelo nem usa sugestões de texto como prova.

## Impedir e corrigir duplicatas

Antes de importar, direcione os arquivos para `.retrodata-local/entrada/nes/media/`, incluindo as subpastas desejadas. Execute `python -B -X utf8 scripts/entrada.py --sistema nes` antes da cópia. A saída contém um objeto JSON por mídia reconhecida. O código 3 bloqueia a importação automática do lote pelo chamador. O código 1 indica erro. O código 0 indica apenas que os itens reconhecidos passaram pela comparação. O comando não copia nem modifica arquivos. Um scraper externo precisa chamar essa etapa para se beneficiar dela.

| Resultado | Ação |
| --- | --- |
| `reutilizar` | Associar o campo correspondente ao caminho ativo devolvido |
| `repetido-na-entrada` | Processar uma única vez os bytes recebidos em subpastas diferentes |
| `revisar-historico` | Conferir os consumidores da cópia já existente |
| `colisao-de-nome` ou `revisar-formato` | Reter a entrada até esclarecer o conflito |
| `novo` | Conferir jogo, papel, formato, procedência e destino antes da importação |

No catálogo, `--midias` agrupa por tamanho e confere SHA-256 integral. A unidade é o sistema. Um caminho pode atender vários jogos e papéis, inclusive `mix` e `extra1`. Entre caminhos ativos de mesmo conteúdo e extensão coerente, a ferramenta prioriza disponibilidade no Git, sufixo de hash, quantidade de referências, comprimento e ordem lexical. O sufixo sozinho nunca decide equivalência. Um campo compartilhado mantém sua função. Imagens visualmente parecidas, recortes e conversões não são fundidos.

- `--inventario` inclui arquivos sem vínculo. `--formatos` permite criar uma cópia com extensão de acordo com a assinatura PNG/JPEG, sem transcodificação. Verifique a decodificação. O original permanece.
- `--recolher` inclui o inventário e propõe reserva somente para cópias com sobrevivente ativo. Protege rastreados, nomes com sufixo de hash correspondente, controles adjacentes e referências detectadas no XML final, em arquivos auxiliares do sistema e nas coleções. Verifique também usos implícitos por temas ou ferramentas externas. Não há descarte automático.
- A transação grava `plano.json`, originais de textos e cópias recolhidas em `.retrodata-local/<lote>/`. Cada movimento revalida origem e sobrevivente. Falhas durante a troca acionam reversão. O marcador `concluido` indica sucesso. Se restar `em-aplicacao`, confira processo, plano, arquivos e hashes antes de liberar outra execução.
- Para reversão manual, suspenda gravações, confira os hashes finais e reverta os lotes do mais recente ao mais antigo. Reponha primeiro as reservas nos caminhos livres originais, depois os textos a partir do lote. Preserve as cópias de extensão ajustada até confirmar ausência de consumidores. Nunca sobrescreva uma edição posterior.

## Ferramentas auxiliares

Dentro de `roms/`, use `./bindBRs.ps1 -VerifyOnly` para conferir o índice e `./NormalizaNomesROMs.ps1 -VerifyOnly -Sistemas nes` para conferência de cartuchos. O primeiro script sem a opção pode gravar o índice e recusa perda de títulos. O segundo simula por padrão. Restrinja `-Fix -Sistemas nes` a uma cópia de ensaio. O fluxo de nomes só trata cartuchos diretos de NES, SNES, Mega Drive e N64. Uma troca pode exigir atualização de saves, coleções e derivados. `-Midias` encaminha ao fluxo Python separadamente.

Os lançadores Bash de Windows precisam do despachante instalado no alvo. Configuração executável, importação de registro e instalação de dependências ficam desativadas por padrão. Só habilite `RETRODATA_ALLOW_CONFIG=1`, `RETRODATA_ALLOW_REG=1` ou `RETRODATA_ALLOW_DEPS=1` depois de conferir o material e o prefixo. Não execute jogos de terceiros para testar o repositório.

Consulte o [RCF](RCF.md) e a [validação da FT-002](.ia.rules/state/requests/FT-002/validacao.md).

## Ativação no Batocera 44

A árvore do projeto representa o conteúdo de `/userdata`. O [complemento de sistema](system/configs/emulationstation/es_systems_retrodata.cfg) troca apenas o comando de `windows` e usa o [despachante](system/configs/emulationstation/retrodata_windows.py). Não substitua `/usr/share/emulationstation/es_systems.cfg`. Se existir outro comando personalizado para Windows, compare as configurações antes de ativar a ponte.

1. Com o frontend parado, preserve uma cópia de quaisquer arquivos homônimos no aparelho. Sincronize primeiro `roms/windows/windows.launcher.sh`, os arquivos `.pc` do catálogo, `gamelist.xml`, os mapas de integridade existentes e os dois scripts `retrodata_windows.py` e `homologar_windows.py` de `system/configs/emulationstation/` nos caminhos correspondentes de `/userdata`. Preserve os jogos e saves. O arquivo Bash compartilhado precisa ser executável na montagem. O Git já registra o modo `100755`. Se a montagem for `noexec`, o diagnóstico recusará a ativação.
2. Coloque `system/configs/emulationstation/es_systems_retrodata.cfg` no mesmo diretório do despachante por último. Uma sincronização que leve apenas a pasta `roms` não instala o complemento.
3. No aparelho, faça a [homologação automatizada](#homologação-automatizada-do-windows-no-batocera-44) para conferir a revisão antes de usar o launcher. A conferência breve abaixo também está disponível para instalações já validadas. Ela não inicia jogos, não cria prefixos e não carrega `config.sh`.

```sh
/usr/bin/python3 -I -B /userdata/system/configs/emulationstation/retrodata_windows.py --verificar
```

O diagnóstico verifica versão, configuração de Windows, presença do comando nativo e do emulador `sh`, modelo de cada arquivo e resolução do Wine. Código 0 indica verificações locais aprovadas. Código 3 indica entradas pendentes. O ID 81459 continua suspenso por segurança. Código 1 indica erro de instalação ou configuração. As definições nativas de pasta e de extensão são preservadas. Se a varredura também mostrar EXEs internos, escolha o `.pc`. A ponte recusa esses EXEs em pastas gerenciadas para não contornar o encaminhador.

4. Reinicie o EmulationStation para recarregar a configuração. Em perfil de teste, abra pelo menu um jogo confiável já validado. Confira `launch.log` na pasta do título. A sessão nova deve registrar `[ROTA]`, `[WINE]` e `[RUN]`. Compare horários para não confundir o resultado com o de uma sessão antiga. Confira imagem, áudio, controle, saída para o menu e retomada do save em perfil separado. A configuração de controle é enviada ao `batocera-launch`. O emulador `sh` usa seu próprio tratamento de saída e não reproduz todas as opções do gerador Wine.
5. Se houver regressão, retire somente `es_systems_retrodata.cfg` do conjunto de arquivos com extensão `.cfg`, restaure os arquivos anteriores que foram trocados e reinicie o frontend. O comando padrão volta a reger Windows. O retorno ao padrão não interpreta os arquivos Bash como pastas de jogo.

[Relatório de integração e fontes da versão 44](.ia.rules/state/requests/FT-002/windows-44.md)

## Homologação automatizada do Windows no Batocera 44

Use o [diagnóstico](system/configs/emulationstation/homologar_windows.py) no terminal do aparelho, com o jogo fechado, após sincronizar a [integração](#ativação-no-batocera-44). É possível repetir a análise depois de uma sessão de teste pelo menu. O programa funciona offline com o Python da imagem. Não instala pacotes nem inicia o EmulationStation, o Wine ou os jogos.

```sh
/usr/bin/python3 -I -B /userdata/system/configs/emulationstation/homologar_windows.py
```

O terminal mostra o resultado e uma nova pasta em `/userdata/system/logs/retrodata-windows/`. Abra `diagnostico.txt` para localizar cada falha e a ação recomendada. Para automação, leia `diagnostico.json` ou acrescente `--stdout` ao comando para obter somente o JSON, sem gravar relatórios. O JSON inclui a instalação, os testes por jogo, os totais por estado e o código de saída. Em falha de publicação o JSON vai ao terminal e a mensagem de erro segue pela saída de erro. Pastas `.parcial-*` não são relatórios concluídos.

| Saída | Como interpretar |
| --- | --- |
| 0 | A instalação e as verificações automáticas passaram. O histórico é evidência indireta. |
| 1 | Houve falha técnica ou de gravação. Confira primeiro `sistema` e depois `jogos`. |
| 3 | Há suspensão ou evidência pendente, sem outra falha. O ID 81459 permanece bloqueado, inclusive para leitura do EXE. |
| 2 | O comando recebeu uma opção inválida. |

O script confere os arquivos de configuração em disco, o plugin `sh` e o launcher antes de consultar o runner com `--verificar`. Não carrega `config.sh`, não importa registros e não executa o Winetricks. A presença dos opcionais é informativa. Para cada arquivo local `.pc`, confere o destino e as duas folhas do [mapa SHA-256](_RCF/sistemas.md). Preserve o mapa previamente validado ao sincronizar a pasta. Um mapa ausente ou divergente exige conferência com a origem. Diretórios `.pc` nativos ficam identificados à parte.

A análise da sessão usa os marcadores nos últimos 128 KiB de `launch.log` e a data e o conteúdo de `.state`. Um prefixo ainda ausente é compatível com o primeiro uso. Sem evidência de sessão pelo menu, o histórico fica pendente. O log não é copiado. Os relatórios incluem nomes de jogos e caminhos locais. Confira esses dados antes de compartilhá-los.

Distribua o diagnóstico, o despachante e o launcher da mesma revisão. Para mudar qualquer um dos dois componentes conferidos, revise o novo código e os testes antes de atualizar os SHA-256 fixados no diagnóstico. O hash do Python normaliza CRLF para LF. O Bash exige LF no arquivo original. O teste funcional de imagem, som, controles, saída e saves continua separado.

## Verificar Windows sem iniciar jogos

O [contrato do Windows](_RCF/sistemas.md) contém o caminho exato, o exemplo de `.pc` e o formato do JSON. Execute `python -B -X utf8 scripts/windows_pc.py --detalhes --excluir-id 81459` para verificar o perfil desta instalação sem ler o executável sinalizado pelo Windows. O código 3 indica pendência. O número é o ID local do jogo, distinto do AppID. O parâmetro `--excluir-id` é repetível.

`--iniciar-vazios` escreve apenas nos mapas vazios existentes, com backup. São conferidos o encaminhador e o executável de destino. Uma divergência não é sobrescrita. Verificar o mapa não inicia o launcher. A montagem do dispositivo precisa permitir execução do launcher e manter as permissões ou o equivalente no sistema alvo. O teste de encaminhamento utiliza Bash e um Wine artificial. O resultado não habilita nenhum jogo automaticamente.

## TV e arcade no Batocera 44

O perfil do miniPC x86_64 com Intel integrada e 8 GB combina uma saída de até 1920×1080 nas duas TVs com a proporção do núcleo. Um jogo 4:3 usa 1440×1080 centralizados em uma saída Full HD 16:9. As faixas laterais preservam a geometria. O PCSX2 inicia em tela cheia, com escala interna 1×, proporção automática, escala inteira e FXAA desligados e pré-carga parcial de texturas. Menos pixels internos reduzem o custo na GPU. Uma TV UHD amplia o sinal Full HD. Os jogos de PC e Steam recebem o limite de saída do lançador. Resolução interna, tela cheia, qualidade e desempenho desses jogos dependem também de cada motor.

### Instalação e reversão

1. No PC, execute `python -B -X utf8 scripts/arcade.py --pacote`. A saída local `.retrodata-local/retrodata44.pyz` contém o instalador, o diagnóstico central, as pontes de arcade e Windows, os mapas de referência e o inventário por hash. A aplicação normal continua restrita ao perfil e à integração arcade. O pacote não precisa de internet. Copie esse arquivo para `/userdata/system/retrodata44.pyz` no Batocera 44. Ao usar o compartilhamento SHARE, a raiz já corresponde a `/userdata`.
2. Feche os jogos e evite alterações simultâneas no menu. Execute a simulação e depois a aplicação no terminal do aparelho. A cópia integral de `batocera.conf` do repositório sobre o arquivo pessoal é desnecessária.

```sh
/usr/bin/python3 -I -B /userdata/system/retrodata44.pyz
/usr/bin/python3 -I -B /userdata/system/retrodata44.pyz --aplicar
```

3. Guarde o ID de `reserva`. Reinicie o Batocera e repita a simulação em cada TV. Confira `resolucao`, `hz`, `filtros`, `alertas` e `alteracoes`. Saída 0 indica plano convergido ou aplicado sem alertas. Saída 3 indica alteração simulada ou alerta, inclusive boot protegido. Saída 1 indica falha. A partição de boot só recebe `es.resolution=max-1920x1080` se o arquivo existir e for gravável. Em boot protegido, ajuste a resolução máxima no menu, confirme após reiniciar e mantenha o limite de vídeo dos jogos. O instalador não remonta partições.
4. Para privilegiar fluidez, use `--aplicar --leve`. O modo leve retira os filtros geridos e mantém o enquadramento. Para desfazer, execute `/usr/bin/python3 -I -B /userdata/system/retrodata44.pyz --restaurar ID`, substituindo ID pelo identificador retornado. Restaure na ordem inversa das aplicações. Arquivos editados depois da aplicação bloqueiam a reversão. As reservas em `/userdata/system/.retrodata-tv/` contêm configurações pessoais e ficam fora do Git e da sincronização.
5. Se a árvore já estiver implantada, `/userdata/system/configs/emulationstation/perfil_tv.py` oferece os mesmos comandos para o vídeo. A versão avulsa pressupõe que os três arquivos de arcade já estejam na pasta do frontend. Para desativar somente a ponte, mova `es_systems_retrodata_arcade.cfg` para fora da pasta em uma reserva local e reinicie o menu. Preserve a sobreposição independente do Windows.

A aplicação ajusta as chaves de geometria reconhecidas também por pasta e jogo nos sistemas do perfil. Remove dimensões fixas do RetroArch e os bloqueios globais de driver e shader. Preserva chaves alheias e avisa sobre outras preferências de vídeo. O perfil procura os passes Slang da imagem 44 em `/usr/share/batocera/shaders` ou nos shaders do usuário. Instala as seleções YAML em `/userdata/shaders/configs/`. NES, SNES e Mega Drive usam xBRZ 2×. The Lion King, The Magical Quest, World of Illusion e Tiny Toon Adventures recebem Anime4K pela identidade exata do arquivo. É uma escolha visual experimental para ilustração 2D. PS2, PS1, N64, arcade e jogos de PC ficam sem esses filtros por padrão. Se faltar um passe, o instalador tenta a alternativa disponível, inclusive xBRZ GLSL local. Em nova execução, erro de shader no último log ou hardware sem confirmação seleciona o modo leve. Não há medição automática de FPS do jogo.

### Arcade por conteúdo

A pasta de arcade catalogada nesta base é `roms/fbneo`. Ao selecionar um título, a ponte compara o SHA-256 com `arcade-44.json`, procura um núcleo disponível e prepara o nome curto em pasta privada, primeiro em `/tmp`, depois no armazenamento de usuário em falta de espaço. A seleção prefere composição exata, depois conjunto completo com extras. Nas novas montagens, a prioridade no miniPC é FBNeo, MAME 2003 Plus e MAME 0.289. A [seleção de núcleos do 44](https://github.com/batocera-linux/batocera.linux/blob/44/package/batocera/core/batocera-system/Config.in#L1146-L1186) inclui MAME 2000 e FBA 2012 para BCM2835. Rotas exclusivas desses dois núcleos ficam condicionais no Intel. A ponte exige a biblioteca e o arquivo de informações correspondentes no aparelho. A pasta inclui o pai verificado quando necessário. Para Neo Geo no MAME, chips de BIOS presentes no acervo, identificados por CRC e SHA-1, recebem os nomes exigidos em um ZIP transitório. O FBNeo encontra `bios/neogeo.zip` diretamente. A sessão conserva os argumentos de controle e usa `batocera-launch`. Ao sair, descarta as cópias. O nome curto e o sistema escolhido afetam a identificação de saves e configurações específicas. Nenhum save anterior é movido. Sem prova de uma rota, o comando original permanece disponível e o erro do núcleo ainda é possível.

Para simular a preparação por jogo sem iniciar o emulador, use no aparelho o comando abaixo. O relatório JSONL vai para a saída padrão. O código 3 indica pelo menos uma entrada sem rota confirmada. O teste faz leitura integral e cópias temporárias, portanto reserve espaço e tempo.

```sh
/usr/bin/python3 -I -B /userdata/system/configs/emulationstation/retrodata_arcade.py --verificar
```

Para atualizar a associação após mudança do acervo, execute no PC `python -B -X utf8 scripts/arcade.py --rotas --recompor --baixar --publicar`. A rede fornece somente catálogos e fontes públicas de drivers com revisão e SHA-256 fixados. A publicação com receitas anteriores ativa a segunda passagem automaticamente. A auditoria de 7z requer o 7-Zip instalado na localização padrão do Windows. Em cache íntegro, omita `--baixar`. A execução testa os arquivos e grava o relatório local `.retrodata-local/rotas-44.json`. O código 3 mantém os casos individuais pendentes. A perda de uma chave publicada bloqueia a troca do mapa. Gere novamente o pacote após revisar o mapa. Nenhuma extensão é trocada para simular uma conversão.

### Núcleos adicionais em imagem de teste

O [fragmento opcional](config/arcade-44.local.common) solicita FBA 2012 e MAME 2000 na compilação x86_64 do Batocera 44. Na árvore de compilação isolada, incorpore as duas opções uma vez em `configs/batocera-board.local.common`. Preserve as demais escolhas. O [arquivo comum oficial](https://github.com/batocera-linux/batocera.linux/blob/44/configs/batocera-board.common#L1) lê esse complemento. Verifique no resultado da compilação as duas opções ativas, `/usr/lib/libretro/{fbalpha,imame4all}_libretro.so` e os respectivos `.info` em `/usr/share/libretro/info/`. Teste em mídia separada com a mesma árvore de dados. Este fragmento não altera a TV, o SSD ou a imagem instalada. A compilação e o carregamento dessas bibliotecas seguem sem homologação.

### Composição e saldo do adendo 12

O ZIP de sessão é calculado a partir das fontes locais. Para MVS, o programa reorganiza planos gráficos e separa amostras descritas no próprio contêiner. Para CP2, lê o ZIP interno. Um 7z com um CP2 idêntico por SHA-256 remete ao CP2 já catalogado. Preserve os dois originais e os ZIPs auxiliares em `roms/fbneo`, mesmo os que não aparecem no menu. O instalador só distribui código, configuração e referências. Uma mudança de nome de doador ou alteração de conteúdo exige nova conferência.

A montagem admite até cinco fontes e 256 MiB de conteúdo resultante. Cada componente exigido precisa corresponder ao tamanho, CRC e SHA-1 quando disponível. A seleção não cria tabelas ausentes. Arquivo divergente, espaço insuficiente ou núcleo ausente impedem aquela tentativa. A ponte tenta alternativas documentadas e preserva o comando nativo se nenhuma servir. Um jogo já iniciado não é relançado. O teste `--verificar` pode demorar porque lê e monta o conteúdo real sem abrir o emulador.

O [saldo das 504 entradas](.ia.rules/state/requests/FT-002/arcade-12.md) usa o retrato local `.retrodata-local/base-504.json` do relatório anterior à recomposição. Na ausência desse arquivo, a exportação repete a primeira passagem e exige o SHA-256 da base original. Com os catálogos em cache e a mesma biblioteca, gere o CSV com `python -B -X utf8 scripts/saldo_arcade.py --exportar`. Após gerar o pacote, execute o mesmo comando sem `--exportar` para conferir arquivos, rotas, dependências e CSV em leitura. A coluna de comparação mostra ausências no ZIP individual, inclusive chips comuns de pai ou BIOS. O nome mais próximo é uma pista de investigação. Use o DAT do núcleo instalado para confirmar a variante antes de fornecer componentes. A presença de um arquivo CHD exige verificar também a edição e o SHA-1 do disco.

### Como recuperar apenas as pendências

Quando a biblioteca e o catálogo continuam os mesmos e você quer aproveitar as rotas já conferidas, feche o monitor e abra o PowerShell na raiz do projeto. Use os três comandos abaixo em ordem.

```powershell
python -B -X utf8 scripts/saldo_arcade.py
python -B -X utf8 scripts/saldo_arcade.py --regularizar
python -B -X utf8 scripts/saldo_arcade.py
```

O primeiro comando verifica o pacote e o relatório existentes. Em caso de divergência, confira se os arquivos locais pertencem à mesma biblioteca. Se apenas o instalador estiver desatualizado, use `python -B -X utf8 scripts/arcade.py --pacote`. O segundo comando procura novas combinações em arquivos locais, testa as montagens e atualiza mapa, relatório, pacote e CSV com proteção contra falha na gravação. O terceiro confere a entrega. Uma nova execução deve manter as associações já aprovadas. O comando não remove originais nem grava uma segunda coleção de jogos.

A recuperação incremental depende do retrato local de 504 entradas, de `rotas-44.json` e das referências verificadas. Os arquivos privados ficam em `.retrodata-local`. Em um novo clone, use o mapa versionado com os arquivos correspondentes. Se o acervo mudou ou ainda não há referências, siga a reconstrução com `--baixar` descrita acima. A opção `--regularizar` usa só o cache local.

Abra `.retrodata-local/arcade-504.csv` no PC que gerou o relatório e filtre a coluna **Grupo**. **Padrão** indica uma montagem para um núcleo previsto no mini PC. **Condicional** exige verificar se o núcleo opcional e seu arquivo de informações estão instalados. **Pendente** indica que falta comprovar uma edição completa. O campo **Diagnóstico** ajuda a localizar chips. Uma indicação por nome precisa ser confirmada no DAT antes de associar outro arquivo. Em caso de CRC inválido, mantenha o original e use uma cópia íntegra para a conferência.

Os contêineres CP2 podem trazer os ZIPs do clone e do pai. O programa aceita apenas a edição indicada quando há dois ZIPs. Os bancos gráficos podem ter metades invertidas ou distribuídas em dois chips. Toda transformação precisa satisfazer a tabela de destino. Para conjuntos divididos, o clone precisa apresentar os chips exclusivos da edição. Na placa Crystal, o MAME escolhe uma das BIOS alternativas. O programa considera a padrão do DAT ou a primeira da lista se o driver não declarou uma padrão.

Consulte o [resultado da revisão](.ia.rules/state/requests/FT-002/arcade-23.md). Para transferir a atualização, siga o [guia de instalação e homologação](GUIA-HOMOLOGACAO.md). O teste local de montagem não comprova partida, som, controles ou desempenho no equipamento.

### Aceite no equipamento

- Em cada TV, desligue zoom e overscan, use o modo de jogo, confirme 1080p e verifique a frequência negociada. Em Area 51, confira a imagem inteira, centrada e sem moldura. Repita com um título vertical, um 4:3 e um 16:9.
- Compare uma cena movimentada de NES, SNES e Mega Drive com e sem filtros. Verifique legibilidade, regularidade, áudio e velocidade nativa, inclusive 50 Hz em jogos PAL. Compare The Lion King com e sem Anime4K.
- No menu, teste 3Stooges, 005 e 1000 Miglia pelos três núcleos, além de Aof e Gyrussce para BIOS e pai. Confirme imagem, comandos, gravação, saída e retomada. Verifique os mesmos itens em PS2 e nos jogos de PC efetivamente disponíveis. Inspecione `/userdata/system/logs/es_launch_stderr.log` após cada falha.

## Dados, conjuntos e retorno de lotes

- `python -B -X utf8 scripts/acervo.py --consultar-wikidata` lê os QIDs de `config/fontes.json` sem cache de data, exige dia gregoriano completo, plataforma e país da edição e registra a revisão com `--aplicar`. O campo `artigo` fixa a identidade da página no idioma `wiki`. Sem ID local, exija o caminho exato associado ao título no sistema. A opção é combinável com `--consultar-steam`. Nenhum modelo decide a gravação.
- `python -B -X utf8 scripts/revisao.py` gera JSONL com título, sistema, ID, região e motivo. É a entrada de triagem para revisão humana ou LocalWorker. O comando é offline. As hipóteses do revisor exigem confirmação antes de entrar na base.
- `python -B -X utf8 scripts/arcade.py --baixar --testar --jsonl` usa o [DAT de arcade do FBNeo](https://github.com/libretro/FBNeo/tree/a251c76229f1637e433b93e29845039752771b6d/dats) indicado pela [receita de compilação da versão 44](https://github.com/batocera-linux/batocera.linux/blob/44/package/batocera/emulators/retroarch/libretro/libretro-fbneo/libretro-fbneo.mk). A opção de download obtém somente o DAT ausente e verifica o SHA-256. Depois, omita `--baixar`. Sem `--testar` a consulta se limita aos diretórios dos pacotes. `exato` significa correspondência de nomes, CRC e tamanhos dos membros catalogados. `split` exige investigar o pai. Conjuntos mesclados não confirmados, extras, BIOS e caminhos de busca exigem conferência antes de qualquer troca. O código 3 mantém a revisão aberta.
- `python -B -X utf8 scripts/psx_ccd.py` testa o 7z com CCD, IMG e SUB. `--preparar` extrai o conjunto em `.retrodata-local/psx/<SHA-256>/`, verifica os arquivos e não publica entradas duplicadas. O suporte do núcleo ao CCD precisa ser conferido no aparelho. A verificação procura 7-Zip nativo no Windows ou no Linux. Veja [como testar nos dois ambientes](#conferir-windows-e-wsl-com-a-mesma-suíte).
- `python -B -X utf8 scripts/controles.py --detalhes` confronta controles avulsos com controles de nomes atuais e SHA-256 integral do jogo. `--aplicar` reserva os antigos comprovados e corrige nomes internos confirmados. Ambiguidades ou hashes divergentes ficam pendentes.
- `python -B -X utf8 scripts/restaurar.py ID_DO_LOTE` verifica o plano e simula a reversão. `--aplicar` reabre o lote para desfazê-lo. O identificador é o nome hexadecimal da pasta de backup. Reverta primeiro os lotes mais recentes que afetaram os mesmos arquivos. Em caso de erro, verifique o marcador e os hashes antes de repetir. A restauração local não desfaz commits do Git.

## Scraper integrado

Comece pelo [guia com exemplos do menu](GUIA-SCRAPER.md). O [Scrapy](https://github.com/scrapy/scrapy) fornece o mecanismo de coleta. A [etapa de processamento de itens](https://docs.scrapy.org/en/latest/topics/item-pipeline.html) valida imagens e encaminha uma entrada temporária a `entrada.comparar` e `entrada.importar`. O cliente da [API ScreenScraper](https://www.screenscraper.fr/webapi2.php) consulta caixas por ID com credenciais do aplicativo. O [Libretro Thumbnails](https://github.com/libretro-thumbnails/libretro-thumbnails) continua disponível sem conta. Consulte o [guia de acesso e prioridades](GUIA-SCRAPER.md).

No Windows, execute da raiz do projeto. Cada linha é independente. A primeira valida o ambiente. A segunda simula um console. A terceira força nova consulta ao índice. A quarta inicia o modo de aplicação contínua.

```powershell
.\scripts\Scraper.cmd --preparar
.\scripts\Scraper.cmd --sistema n64
.\scripts\Scraper.cmd --sistema n64 --atualizar
.\scripts\Scraper.cmd --sistema n64 --observar --aplicar
```

O lançador procura Python de 3.11 a 3.14. No Windows x64, se necessário, prepara Python portátil via uv com verificação do pacote. No Linux de manutenção, use `python3 -I -B -X utf8 scripts/scraper.py --sistema n64` com Python nessa faixa e o módulo venv. Cada plataforma usa seu próprio ambiente na pasta privada. O instalador confere importações e dependências, tenta o cache de pacotes e recorre ao PyPI. A primeira instalação precisa de internet. O mini PC pode apenas receber o resultado.

### Configuração e identidade

Em [config/scraper.json](config/scraper.json), conserve `versao` igual a 1. Listas de opções precisam de ao menos um valor, sem repetição.

| Opção | Efeito |
|---|---|
| `sistemas` | Ordena o menu e limita os consoles. São aceitos n64, nes, snes, megadrive, psx e ps2. |
| `mercados` | Prioridade entre regiões declaradas da edição. Ordem inicial br, pt, us, eu, jp, au, wor. |
| `caixas3d_publicas` | Ativo por padrão. Consulta fontes gratuitas sem credenciais quando não há caixa 3D elegível do ScreenScraper. |
| `screenscraper` | Ativo por padrão. A opção 8 pede os dados do aplicativo e, opcionalmente, da conta. Contato direto por HTTPS, limite de uma consulta por vez e pausa de um segundo entre pedidos. |
| `campos` | `thumbnail` permite procurar a caixa 3D, a capa 2D e depois Named_Boxarts e `image` busca a captura em Named_Snaps. Para arquivos novos, mantenha as pastas correspondentes `media/image` e `media/screenshots`. |
| `limite` | De 1 a 500 imagens de origem distintas por sistema por rodada. Padrão 30. |
| `dias_cache` | De 0 a 90 dias de validade do índice. Padrão 7. A opção `--atualizar` renova o índice e preserva os campos preenchidos. |
| `intervalo` | De 60 a 86400 segundos entre verificações de catálogo e configuração. Padrão 180. |
| `ajustes` | Lista opcional de exceções verificadas, inicialmente vazia. Uma entrada por sistema e caminho. |

Para corrigir um jogo, copie o atributo `id` como texto e o conteúdo exato de `path` do mesmo registro do XML. Obtenha o SHA-256 do arquivo físico indicado, inclusive se for um arquivo compactado. No PowerShell da raiz, substitua o caminho fictício antes de executar.

```powershell
(Get-FileHash -LiteralPath '.\roms\n64\Exemplo [123].7z' -Algorithm SHA256).Hash.ToLowerInvariant()
```

Modelo de um objeto para inserir entre os colchetes de `ajustes`. Substitua os quatro valores de identidade. Use só os campos opcionais necessários.

```json
{
  "sistema": "n64",
  "caminho": "./Exemplo [123].7z",
  "id": "123",
  "sha256": "0000000000000000000000000000000000000000000000000000000000000000",
  "nome": "Exemplo corrigido [123]",
  "regiao": "us",
  "titulo_fonte": "Example"
}
```

`nome` altera o nome exibido e deve preservar os identificadores entre colchetes e as marcações entre parênteses. `regiao` requer evidência da edição. `titulo_fonte` determina apenas o título consultado, sem a região final e sem extensão. Uma identidade divergente interrompe a publicação daquele sistema. Para SNES sem região nem ajuste explícito, o coletor pode reconhecer uma edição pelo [cabeçalho](https://snes.nesdev.org/wiki/ROM_header) após conferir a identidade e os dados do cartucho. Uma tradução BR ou PT não basta para definir a região.

A publicação por sistema protege os campos já ocupados. Compara os bytes por SHA-256 entre subpastas do sistema, prioriza as mídias em uso e mantém uma só cópia nova por conteúdo. O nome novo deriva de `title` ou `name`, seguido por hífen e os 12 últimos dígitos hexadecimais do hash em maiúsculas. O arquivo lateral `.sha256` traz o valor completo. As reservas ficam na pasta privada. Os relatórios mais recentes são `.retrodata-local/scraper-<sistema>.txt` e `.json`.

### Índices de caixas 3D

O [módulo de caixas públicas](scripts/caixas3d.py) usa a biblioteca padrão de Python e a conferência de PNG já utilizada pelo coletor. Os repositórios, revisões e hashes esperados ficam no código. O [Justme488](https://github.com/Justme488/3-D-Box-Art/tree/92dc600403b035c25a2ea51100f7a0e914b89495) usa nomes em `Named_Boxarts`. Cada uma das coleções xlenore para [PlayStation](https://github.com/xlenore/psx-covers/tree/2cf4ba0b378f0f18e09783e7e48eb26f0bb6f0fd) e [PS2](https://github.com/xlenore/ps2-covers/tree/08a8734ee31aca74a7471425f73384f16e29ecbc) associa arquivos PNG aos códigos dos discos. O projeto reutiliza as referências públicas de cada versão e exclui as caixas genéricas de PS2.

A consulta aceita somente correspondências de mercado e nome normalizado. Não retira revisão, número de disco ou sufixo de edição para forçar um resultado. Arquivos com uma lista explícita de países podem atender aos respectivos mercados quando a referência é única. As fontes públicas exigem região confirmada. As exceções locais de título e região seguem as mesmas regras de identidade do scraper.

Os índices ficam em `.retrodata-local/caixas3d/` por SHA-256. O prazo é `dias_cache`. A opção `--atualizar` tenta obter novamente a versão aprovada. Se a fonte falhar, um índice anterior com o hash correto continua utilizável. Sem índice válido o programa passa ao próximo provedor. Não apague as reservas para renovar o cache.

A fonte principal das imagens é o GitHub e o espelho é o jsDelivr. O coletor verifica o tamanho, o identificador do objeto Git e a leitura da imagem antes do SHA-256 da mídia. O lote usa a mesma área temporária e a mesma transação das outras fontes. Se o Libretro ficar indisponível após a validação das caixas, confira os avisos no relatório e repita a busca para os campos restantes.

Para atualizar as referências públicas em manutenção, confira a nova revisão do provedor, valide as bases de nomes, os mercados e a lista de genéricos, recalcule os hashes dos arquivos de referência e da lista compacta produzida por `reduzir`, depois execute `test_caixas3d.py` e o ensaio de N64 antes de publicar. A versão fixada evita que uma alteração remota troque silenciosamente os dados usados em uma repetição.

### Nomes físicos dos cartuchos

Se precisar conferir nomes físicos, rode `.\scripts\Scraper.cmd --sistema n64 --organizar-cartuchos`. Esse comando chama o normalizador do projeto em modo de verificação. Ele exige PowerShell 7 e uma única seleção entre n64, nes, snes e megadrive. Depois de revisar e guardar uma cópia externa, acrescentar `--aplicar` permite a correção por `-Fix` após a etapa de mídias e a verificação. Essa operação é separada. A opção 4 do menu restaura somente o lote de mídias e catálogo. O observador não renomeia ROMs.

## Integração por manifesto de scraper

Para imagens PNG ou JPEG, o scraper externo deposita os arquivos em `.retrodata-local/entrada/<sistema>/media/` e escreve `manifesto.json` ao lado da pasta `media`. Um exemplo fictício mostra a mesma entrada em dois papéis.

```json
{
  "versao": 1,
  "sistema": "nes",
  "itens": [
    {"jogo": "./Exemplo.nes", "campo": "image", "entrada": "./media/image/foto.png"},
    {"jogo": "./Exemplo.nes", "campo": "mix", "entrada": "./media/image/foto.png"}
  ]
}
```

O chamador executa `python -B -X utf8 scripts/entrada.py --sistema nes --manifesto`, verifica o JSON e acrescenta `--aplicar` para efetivar. A pasta de destino deve existir. O script exige mapeamento de todas as mídias reconhecidas da entrada, recusa conflitos e mantém papéis existentes. O arquivo novo usa título e sufixo do hash. A segunda associação reutiliza a mesma imagem. O manifesto e as entradas continuam na área local. O Scrapy integrado executa a comparação e a importação diretamente em uma área temporária exclusiva. Para outra ferramenta de coleta, configure a chamada acima no evento de conclusão dela.

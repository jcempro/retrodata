<!-- JeanCarloEM · https://github.com/jcempro/retrodata · MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia. Referência RCF.md. -->

# Como conferir o mini PC e trazer o diagnóstico para o Windows

Para obter um novo relatório sem usar o terminal do mini PC, abra [Instalar.cmd](scripts/Instalar.cmd). Para copiar apenas o último relatório existente, abra **Diagnostico.cmd** na pasta `scripts` do Windows. Para investigar uma falha nova, primeiro repita o problema na TV, volte ao menu e execute o [teste completo](#2-executar-o-teste-completo). Assim o log do último jogo ainda estará disponível.

## Instalar ou atualizar pelo Windows

Use [Instalar.cmd](scripts/Instalar.cmd) para fazer tudo em uma única execução. O Windows cria o pacote atualizado, conecta por SSH, confere o Batocera 44 de 64 bits, transfere o pacote pelo SHARE, habilita o serviço, executa a homologação completa e traz o diagnóstico. O mini PC continua usando ext4. Nenhum jogo é iniciado. Este procedimento instala o diagnóstico e preserva as preferências de jogo.

### Primeira conexão

1. Ligue os dois computadores na mesma rede de confiança. Deixe o mini PC no menu sem jogos abertos. O serviço SSH do aparelho precisa estar acessível. O instalador não consegue ligar o SSH através de uma conexão ainda inexistente.
2. Use Python 3.11 a 3.14 e o cliente OpenSSH do Windows ou do Git para Windows. Se já utiliza o scraper, o atalho também reconhece o ambiente privado dele.
3. Abra o PowerShell na pasta do projeto. Se o aparelho já aceita a sua chave SSH e o Windows já conhece a identidade do servidor, abra **Instalar.cmd** diretamente. Em uma primeira conexão, use o modo interativo abaixo. O cliente SSH pode pedir a confirmação da identidade do aparelho e a senha no próprio Windows. Confira a impressão digital por uma fonte confiável antes de aceitar. Nunca informe senha na linha de comando ou no chat.

```powershell
.\scripts\Instalar.cmd --interativo
```

Se o nome BATOCERA não funcionar, substitua o endereço de exemplo pelo IP do mini PC. Use depois o mesmo nome ou IP para o qual confirmou a identidade.

```powershell
.\scripts\Instalar.cmd --host 192.168.1.50 --interativo
```

Para rodar sem perguntas no Windows, o servidor deve estar no cadastro de hosts conhecidos do OpenSSH e aceitar uma chave já configurada ou disponível no agente SSH. O instalador não cadastra chaves, não salva a senha e não aceita automaticamente identidades desconhecidas. Se a identidade do servidor mudar, confira o motivo antes de atualizar o cadastro. [Configuração do cliente OpenSSH](https://man.openbsd.org/ssh_config).

### Próximas execuções

Abra **Instalar.cmd** para usar o nome BATOCERA ou execute uma das linhas abaixo. A segunda evita até a tentativa de abrir a pasta compartilhada. Use-a se a rede bloquear SMB ou se o Windows demorar para abrir o SHARE.

```powershell
.\scripts\Instalar.cmd --host 192.168.1.50
.\scripts\Instalar.cmd --host 192.168.1.50 --somente-ssh
```

O serviço **Retrodata44** é habilitado para as próximas inicializações e a habilitação é conferida com a lista de serviços do Batocera. O teste completo roda imediatamente. Não é preciso reiniciar nem selecionar uma opção na TV. [Comandos de serviço do Batocera 44](https://github.com/batocera-linux/batocera.linux/blob/44/package/batocera/core/batocera-scripts/scripts/batocera-services).

O relatório do Windows fica em **`.retrodata-local\batocera44\diagnostico.json`**. Cada nova execução precisa ter um identificador diferente, corresponder ao pacote enviado e passar na conferência de hash. Caso o SHARE falhe ou mostre um log antigo, o instalador solicita o resultado pelo mesmo canal SSH.

- **Serviço habilitado. Log validado** confirma a instalação e a coleta. Ainda podem existir falhas de jogos no relatório. Os códigos 1 e 3 informam o resultado dos testes.
- **Código 2** indica que a operação não pôde ser confirmada. Confira o IP, a conexão, a identidade SSH, espaço em disco e permissões. Feche o Wine e os jogos. Após uma queda de rede, repita o comando. A cópia anterior no PC pode estar desatualizada.
- **Reserva da instalação** identifica a cópia anterior do pacote e do serviço quando houve mudança. Um serviço personalizado é preservado. A atualização tenta desfazer a troca se não conseguir habilitar o serviço ou produzir um novo relatório. A habilitação é uma opção separada no Batocera. Para desfazer voluntariamente, use as instruções de restauração no passo 3.

Os passos seguintes explicam o procedimento manual alternativo, os reparos de vídeo opcionais e a leitura do relatório. Não repita a instalação manual após uma instalação automática bem-sucedida.

## 1. Preparar o aparelho

Use o Batocera 44 para PC de 64 bits. Deixe a TV ligada na entrada HDMI correta, conecte os controles e feche os jogos. O mini PC e o Windows devem estar na mesma rede de confiança.

1. No Explorador de Arquivos do Windows, clique na barra de endereço e cole `\\BATOCERA\share\system`. Se o nome não funcionar, troque apenas `BATOCERA` pelo endereço IP mostrado no menu de rede do aparelho. Se a pasta não abrir, confira o compartilhamento de rede e as credenciais do Batocera.
2. Copie **retrodata44.pyz** de `.retrodata-local` do projeto para essa pasta. Preserve a versão anterior se houver uma. O arquivo é um programa, deixe-o compactado. Se precisar recriá-lo, abra o PowerShell na pasta do projeto e execute `python -B -X utf8 scripts/arcade.py --pacote`. Use somente a cópia gerada pelo projeto de confiança.
3. Abra o terminal do Batocera. Também pode usar o PowerShell do Windows com `ssh root@BATOCERA` se o acesso SSH estiver habilitado. Use a senha configurada no aparelho. Digite os comandos dos passos 2 e 3 **no Batocera**.

O SSD pode permanecer em ext4. A pasta SHARE mostra pela rede o conteúdo de `/userdata`. Não acrescente outra pasta chamada userdata e recuse eventual oferta do Windows para formatar o SSD. [Localização dos dados no Batocera](https://wiki.batocera.org/built_file_manager).

## 2. Executar o teste completo

```sh
/usr/bin/python3 -I -B /userdata/system/retrodata44.pyz --homologar
```

Aguarde o terminal voltar a aceitar comandos. A conferência dos arquivos e a simulação das rotas de arcade podem demorar. O teste cria arquivos temporários, publica o relatório e mantém as preferências. Nenhum jogo é iniciado. A versão do Wine é consultada sem abrir um jogo ou instalar dependências.

| Grupo | O que é conferido |
|---|---|
| TV e GPU | Saída HDMI ativa, modos anunciados, resolução, frequência, acesso à GPU, OpenGL, Vulkan e sinais de renderização por software |
| Áudio e controles | Saídas, mudo, tentativa de abrir áudio com um segundo de silêncio, dispositivos de controle acessíveis e detecção por SDL |
| SSD e sistema | Batocera 44, arquitetura, montagem de /userdata, ext4, espaço, permissão de execução e teste de gravar, substituir e reler |
| Projeto | Integridade e sintaxe dos componentes do pacote, versões das pontes instaladas, perfil de TV, presets, coleções, catálogos e caminhos dos jogos nos oito sistemas |
| Emuladores | RetroArch, núcleos e arquivos de informação conhecidos, emuladores independentes, BIOS de PS2, PSX e Neo Geo, simulação do arcade, Wine, scripts Bash, entradas .pc e mapas do Windows |
| Histórico | Indícios de falha no último lançamento, incidentes do arcade e resultados por ID do diagnóstico Windows |

O pacote verifica os componentes destinados ao aparelho. Os programas de manutenção do PC entram no inventário da entrega. Os testes que executam esses programas ficam [no Windows e no WSL](MANUTENCAO.md#conferir-windows-e-wsl-com-a-mesma-suíte). A entrada suspensa 81459 permanece bloqueada.

**OK** confirma a medição indicada. **PENDENTE** significa que falta evidência ou há algo a conferir. **FALHA** indica erro detectado. Um comando ausente pode impedir uma medição. O código de saída 1 indica falha, 2 indica problema para executar ou publicar e 3 indica pendência sem falha. O teste físico fica pendente mesmo quando todas as medições passam.

## 3. Corrigir e automatizar

Para aplicar o perfil de TV e repor integrações ausentes, feche também o Wine. Preserve uma cópia das configurações antes da primeira aplicação. Execute uma vez o comando abaixo.

```sh
/usr/bin/python3 -I -B /userdata/system/retrodata44.pyz --homologar --corrigir --instalar-servico
```

O corretor salva uma reserva, aplica os ajustes conhecidos de vídeo em SHARE e confere novamente. Ele só repõe arquivos das pontes em grupos sem divergências. A ponte Windows requer o lançador compatível. O corretor preserva arquivos personalizados das pontes, ROMs, BIOS, saves, partições e /boot. Ele não troca drivers nem escolhe uma saída de áudio no seu lugar. Para corrigir sem instalar o serviço, retire `--instalar-servico`. Para privilegiar desempenho, acrescente `--leve` ao comando de correção.

Anote o código exibido após **Reserva**. No menu do Batocera, abra **Configurações do sistema → Serviços**, ative **Retrodata44** e reinicie. Se a opção ainda não aparecer, reinicie para atualizar a lista. [Serviços do Batocera](https://www.wiki.batocera.org/scripting_services_rules_examples).

O serviço aguarda 45 segundos, verifica a assinatura SHA-256 esperada do pacote e faz uma conferência rápida. Ele preserva o último teste completo. Não faz reparos, não simula a biblioteca de arcade e não testa o fluxo de som. Ao trocar de pacote, repita o comando de instalação para atualizar a assinatura. Se o horário do relatório não mudar, confira a ativação do serviço e execute o teste completo pelo terminal.

Para desfazer, desative o serviço, feche os jogos e substitua ID pelo código da reserva. Se houve várias aplicações, comece pela última. Uma edição posterior bloqueia a restauração daquele conjunto.

```sh
/usr/bin/python3 -I -B /userdata/system/retrodata44.pyz --restaurar ID
```

## 4. Trazer um único arquivo para análise

O arquivo do aparelho é `/userdata/system/logs/retrodata/diagnostico.json`. No Windows, escolha uma das opções.

- **Cópia automática pelo Windows** — Abra [Diagnostico.cmd](scripts/Diagnostico.cmd). Com Python instalado, ele busca o relatório pela rede, valida a estrutura e guarda a cópia em `.retrodata-local\batocera44\diagnostico.json`. Se o conteúdo mudou, preserva a versão anterior pelo seu hash.
- **Cópia manual** — Cole `\\BATOCERA\share\system\logs\retrodata` no Explorador. Copie `diagnostico.json` para o PC. Para importar uma cópia em Downloads, use o comando abaixo no PowerShell da pasta do projeto.

```powershell
.\scripts\Diagnostico.cmd --origem "$env:USERPROFILE\Downloads\diagnostico.json"
```

Confira a data UTC exibida. Se a leitura falhar, a cópia antiga não comprova o estado atual. Se não houver espaço para publicar, salve o JSON exibido no terminal. Um log preexistente inválido é preservado. Guarde-o com outro nome antes de repetir o teste.

Anexe **somente diagnostico.json** ao chat ou indique a cópia local deste projeto. Informe o jogo, a TV, o horário e o que aconteceu. O programa não envia o arquivo pela internet. Ele registra códigos de erro e alguns nomes de arquivos da entrega. Evite enviar configurações pessoais, reservas ou logs brutos.

O campo `ultima` guarda a execução mais recente. Quando ela é rápida, `completa` conserva a medição detalhada anterior, se houver. `historico` guarda até dez resumos anteriores, inclusive códigos de reserva. O arquivo tem limite de 1 MiB.

## 5. Confirmar na TV

Em cada TV, abra pelo menu um jogo de PS2, um de arcade e um de Windows. Confira se a imagem está centralizada, sem cortes ou distorção. Barras laterais podem ser normais em jogos 4:3. Confira fluidez, som, botões de cada controle, salvamento e retorno ao menu. Se algo falhar, volte ao passo 2 antes de abrir outro jogo.

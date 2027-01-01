<!-- JeanCarloEM · https://github.com/jcempro/retrodata · MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia. Referência RCF.md. -->

# Como conferir o mini PC e trazer o diagnóstico para o Windows

Se já fez a instalação, abra **Diagnostico.cmd** na pasta `scripts` do Windows. Para investigar uma falha nova, primeiro repita o problema na TV, volte ao menu e execute o [teste completo](#2-executar-o-teste-completo). Assim o log do último jogo ainda estará disponível.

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

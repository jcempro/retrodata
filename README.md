<!-- JeanCarloEM · https://github.com/jcempro/retrodata · MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso e distribuição sob os termos da licença, sem garantia. Referência RCF.md. -->
# retrodata

Configuração, catálogos e ferramentas para manter um acervo Batocera em português. O repositório reúne dados de usuário e scripts de preparação. Para jogar, é preciso uma instalação compatível, com os jogos, mídias e BIOS apropriados disponíveis localmente.

## Começar pelo Windows

- [Instalar ou atualizar o diagnóstico do mini PC](GUIA-HOMOLOGACAO.md) usando [Instalar.cmd](scripts/Instalar.cmd).
- [Obter caixas 3D sem senha](GUIA-SCRAPER.md#caixas-3d-sem-senha) na opção **1** de [Scraper.cmd](scripts/Scraper.cmd). A opção **8** também permite incluir o ScreenScraper.
- [Consultar todos os scripts e bibliotecas](GUIA-FERRAMENTAS.md) por tarefa, configuração e efeito nos arquivos.
- [Conferir arquivos e ativar a proteção do Git em um novo clone](GUIA-FERRAMENTAS.md#conferir-o-que-vai-para-o-git).

## Primeira conferência

Abra a raiz com Git e PowerShell. Para contar as entradas dos catálogos presentes sem iniciar jogos nem alterar arquivos, execute o exemplo testado com PowerShell 7.7.

```powershell
git status --short --branch
Get-ChildItem -Path 'roms/*/gamelist.xml' -File | ForEach-Object {
    $catalogo = [xml](Get-Content -LiteralPath $_.FullName -Raw -Encoding UTF8)
    [pscustomobject]@{
        Sistema = $_.Directory.Name
        Jogos = $catalogo.SelectNodes('/gameList/game').Count
    }
}
```

O resultado depende dos sistemas disponíveis. A presença do XML em um clone não confirma que os caminhos estejam disponíveis na máquina. Consulte o [diagnóstico da base](.ia.rules/state/requests/FT-001/diagnostico.md) antes de aplicar mudanças.

## Onde trabalhar

- Em `roms/<sistema>/`, confira `gamelist.xml`, jogos, mídias e exportações. O título exibido e o nome físico têm funções distintas, sobretudo no arcade.
- Em `system/batocera.conf`, confira idioma, áudio, controles e emuladores. Os arquivos `custom-*.cfg` guardam coleções do EmulationStation.
- Em `bios/`, compare o requisito do núcleo com a verificação de BIOS da instalação. Em `music/`, confira o conteúdo destinado ao menu.
- Em `roms/`, [bindBRs.ps1](roms/bindBRs.ps1) refaz o índice de nomes BR. Use `-VerifyOnly` para conferir. [NormalizaNomesROMs.ps1](roms/NormalizaNomesROMs.ps1) simula por padrão. Reserve `-Fix` para uma cópia de teste com seleção explícita.

## Conferir o Batocera 44 e trazer o log para o Windows

Siga o [guia de homologação no mini PC](GUIA-HOMOLOGACAO.md) para verificar a instalação nas duas TVs, aplicar correções reversíveis e ativar a conferência rápida ao ligar. Para recolher o diagnóstico pelo SHARE, abra [Diagnostico.cmd](scripts/Diagnostico.cmd). O SSD pode permanecer em ext4.

## Procurar jogos para jogar com amigos

Abra o [guia das coleções](GUIA-COLECOES.md) para exibir gêneros, Coop, Versus e número de jogadores na TV. As [listas do Batocera](system/configs/emulationstation/collections) usam os arquivos existentes. Para atualizá-las no Windows, abra [Scraper.cmd](scripts/Scraper.cmd) e escolha **6** para simular ou **7** para aplicar.

## Capas dos jogos

No Windows, abra [Scraper.cmd](scripts/Scraper.cmd) e escolha **1** para simular. O programa prepara as dependências e mostra o que encontrou sem alterar a biblioteca. O [guia passo a passo](GUIA-SCRAPER.md) explica como aplicar, desfazer e transferir o resultado para o Batocera.

## Monitor de manutenção

Abra [Monitorar.cmd](scripts/Monitorar.cmd) para acompanhar o arcade e conferir a entrada de mídias enquanto trabalha. A janela mostra quando o instalador foi atualizado. Use Ctrl+C para parar. Veja [gatilhos, simulação e diagnóstico](MANUTENCAO.md#monitor-local-e-gatilhos).

## TV e arcade

O [perfil do miniPC para Batocera 44](MANUTENCAO.md#tv-e-arcade-no-batocera-44) limita a saída a Full HD, conserva a proporção e seleciona filtros em jogos 2D. O instalador local inclui a ponte de arcade por conteúdo. Confira a simulação antes de aplicar e guarde o ID de reversão. A [verificação inicial](.ia.rules/state/requests/FT-002/tv-arcade.md), o [saldo das 504 entradas](.ia.rules/state/requests/FT-002/arcade-12.md) e a [revisão das 255 pendências](.ia.rules/state/requests/FT-002/arcade-23.md) separam as rotas padrão das que exigem núcleos adicionais e dos testes nas TVs.

## Windows

O [contrato local de acionamento](_RCF/sistemas.md) segue o caminho do catálogo ao arquivo Bash `.pc`, ao [windows.launcher.sh](roms/windows/windows.launcher.sh) e ao Wine. Os mapas `.sha256.json` são usados pela [conferência de integridade](scripts/windows_pc.py). Há exemplos de chamada, parâmetros, prefixos, controles opcionais e tratamento de falha. O [complemento do EmulationStation](system/configs/emulationstation/es_systems_retrodata.cfg) envia os encaminhadores locais ao emulador `sh` por meio do `batocera-launch`. Consulte a [ativação e o diagnóstico no Batocera 44](MANUTENCAO.md#ativação-no-batocera-44) antes de sincronizar o aparelho.

O [script de homologação](system/configs/emulationstation/homologar_windows.py) verifica a instalação, os mapas do acervo, o Wine e o histórico no próprio aparelho, sem iniciar jogos. Consulte o [comando e a interpretação dos relatórios](MANUTENCAO.md#homologação-automatizada-do-windows-no-batocera-44).

## Documentação e manutenção

Consulte o [guia de manutenção](MANUTENCAO.md) para conferir entradas de scrapers, reaproveitar mídias por SHA-256, completar metadados, testar BIOS e recuperar lotes. Na raiz, `python -B -X utf8 scripts/acervo.py --completar --midias` simula o plano offline sem escrever no acervo. A consulta à Steam é opcional. Veja os [resultados e pendências no Batocera 44](.ia.rules/state/requests/FT-002/validacao.md).

[RCF](RCF.md) define o contrato do acervo. [AGENTS.md](AGENTS.md) rege a atuação da IA. O [resumo das frentes](handoff.md) mostra o trabalho pendente.

A governança recebida usa Node.js com alvo 24+ e npm. Na raiz, `npm run agent:rcf` confere a descoberta dos módulos e o mapa adotado. `npm run agent:rcf:trace -- validate` confere as assinaturas. Esses comandos validam documentação e rastreabilidade. Os testes de execução dependem do equipamento Batocera.

## Autoria, repositório e licença

Autoria identificada no histórico do projeto — JeanCarloEM. [Repositório retrodata](https://github.com/jcempro/retrodata) · [Mozilla Public License 2.0](LICENSE). Uso e distribuição do material coberto seguem a licença. Jogos, firmware, ferramentas e outros itens de terceiros mantêm suas condições próprias.

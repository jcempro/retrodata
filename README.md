<!-- JeanCarloEM · https://github.com/jcempro/retrodata · MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso e distribuição sob os termos da licença, sem garantia. Referência RCF.md. -->
# retrodata

Configuração, catálogos e ferramentas para manter um acervo Batocera em português. O repositório reúne dados de usuário e scripts de preparação. Para jogar, é preciso uma instalação compatível, com os jogos, mídias e BIOS apropriados disponíveis localmente.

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
- Em `roms/`, [bindBRs.ps1](roms/bindBRs.ps1) refaz o índice de nomes BR. [NormalizaNomesROMs.ps1](roms/NormalizaNomesROMs.ps1) usa o diretório corrente e **altera arquivos mesmo sem `-Fix`**. Restrinja ensaios a uma cópia isolada com backup. Há riscos conhecidos em arcade, lançadores Windows e arquivos de integridade.

## Documentação e manutenção

[RCF](RCF.md) define o contrato do acervo. [AGENTS.md](AGENTS.md) rege a atuação da IA. O [resumo das frentes](handoff.md) mostra o trabalho pendente.

A governança recebida usa Node.js com alvo 24+ e npm. Na raiz, `npm run agent:rcf` confere a descoberta dos módulos e o mapa adotado. `npm run agent:rcf:trace -- validate` confere as assinaturas. Esses comandos validam documentação e rastreabilidade. Os testes de execução dependem do equipamento Batocera.

## Autoria, repositório e licença

Autoria identificada no histórico do projeto — JeanCarloEM. [Repositório retrodata](https://github.com/jcempro/retrodata) · [Mozilla Public License 2.0](LICENSE). Uso e distribuição do material coberto seguem a licença. Jogos, firmware, ferramentas e outros itens de terceiros mantêm suas condições próprias.

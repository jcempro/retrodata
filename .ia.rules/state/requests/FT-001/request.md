

## DEFINIÇÕES

- **PROJETO:** repositório/pasta Batocera, contendo configurações, scripts, ferramentas, ROMs, BIOS, jogos, músicas, imagens, metadados e demais componentes, próprios ou adicionados.
- **ESCOPO DE DESENVOLVIMENTO:** estrutura, organização, classificação, configuração, integração e manutenção do ambiente Batocera, incluindo `gamelist.xml`, emuladores, metadados, assets e consistência de BIOS.
- **ATIVOS NÃO PROGRAMÁVEIS:** ROMs, jogos, BIOS, músicas, imagens e demais arquivos binários ou conteúdos de terceiros. Podem ser objetos de classificação, organização, catalogação e gerenciamento, mas NÃO constituem escopo de programação ou desenvolvimento de seu conteúdo.
- **ARQUIVOS RASTREADOS:** arquivos versionados pelo Git, que DEVEM ser considerados fontes essenciais para compreender o contexto, a arquitetura e o funcionamento do PROJETO.
- **ARQUIVOS IGNORADOS:** arquivos não rastreados por regras do Git, predominantemente assets e conteúdos manejáveis, sujeitos à organização e classificação quando pertinente, mas NÃO tratados como código-fonte programável.
- **REFERÊNCIAS OPERACIONAIS:** scripts, configurações, ferramentas e documentação existentes, incluindo `NormalizaNomesROMs.ps1`, `bindBRs.ps1`, `brs.json`, `utilitários-conversor` e scripts Python (`.py`).
- **GOVERNANÇA:** conjunto de normas e mecanismos aplicáveis ao repositório, que DEVE ser respeitado na elaboração e aplicação do RCF.

# Compreender, organizar e normatizar o projeto Batocera mediante RCF

## Objetivo

Inspecionar e compreender integralmente o PROJETO, identificando sua finalidade, estrutura, funcionamento, ferramentas, scripts, configurações, dependências e critérios de organização, para elaborar e implementar um **Reference Compliance Framework (RCF)** próprio, em conformidade com a GOVERNANÇA.

A atuação DEVE concentrar-se na evolução, organização, configuração e manutenção do ambiente Batocera, sem confundir esse trabalho com desenvolvimento de jogos, ROMs, BIOS ou ferramentas de terceiros.

## Diretrizes obrigatórias

1. **Compreensão do estado real:** examinar o repositório e sua estrutura, identificando os componentes, suas responsabilidades, relações, dependências e finalidades. Considerar a quantidade e a diversidade de arquivos, sem presumir que todo o conteúdo da pasta constitua código ou escopo de desenvolvimento.

2. **Rastreamento e interpretação:** inspecionar os arquivos rastreados pelo Git como fontes essenciais para compreender o contexto e o escopo. Examinar também os arquivos ignorados, identificando-os como ativos potencialmente manejáveis, especialmente ROMs, BIOS, jogos e outros assets, sem tratá-los automaticamente como fontes de implementação. Respeitar essa distinção durante toda a análise e execução.

3. **Scripts e ferramentas:** ler, rastrear e compreender os scripts, ferramentas e respectivas relações, incluindo obrigatoriamente:
   - `NormalizaNomesROMs.ps1`;
   - `bindBRs.ps1`;
   - `brs.json`;
   - `utilitários-conversor`;
   - todos os scripts Python (`.py`) e demais scripts existentes.

   Identificar o propósito, funcionamento, entradas, saídas, dependências e efeitos de cada recurso relevante. O `utilitários-conversor` é uma ferramenta de terceiros, NÃO um componente destinado a desenvolvimento ou programação própria; deve ser compreendido e utilizado, quando pertinente, sem assumir sua manutenção ou modificação.

4. **Delimitação de escopo:** são responsabilidades do PROJETO:
   - Evoluir, reorganizar e manter a estrutura de diretórios e a organização do Batocera, observando suas convenções e melhores práticas.
   - Organizar, classificar e catalogar ROMs, jogos, músicas e demais assets.
   - Manter e regularizar `gamelist.xml`, metadados, imagens, fotografias, thumbnails e demais recursos associados aos jogos.
   - Configurar e manter o Batocera e seus emuladores, considerando compatibilidade e consistência.
   - Identificar e regularizar inconsistências relacionadas a BIOS, incluindo sua organização, identificação, associação e configuração.
   - Integrar e manter os scripts e ferramentas próprios que viabilizam essas operações.

   NÃO constituem escopo de desenvolvimento a programação de ROMs, criação ou implementação de jogos, desenvolvimento de BIOS ou programação do conteúdo de outros ativos não programáveis. A classificação, organização, verificação de consistência e configuração desses ativos permanecem no escopo quando pertinentes ao funcionamento do Batocera.

5. **Conformidade com Batocera:** toda evolução estrutural, organização, configuração e integração DEVE respeitar as convenções, os padrões, os requisitos de compatibilidade e as melhores práticas efetivamente aplicáveis ao Batocera. A estrutura existente PODE ser reorganizada, modificada ou ampliada quando necessário, sem preservar artificialmente disposições inadequadas.

6. **Metadados e assets:** todos os `gamelist.xml` DEVEM obedecer aos padrões de metadados reconhecidos pelo Batocera. Imagens, fotografias, thumbnails e demais assets associados aos jogos DEVEM seguir os respectivos padrões, formatos, nomenclaturas, associações e convenções aplicáveis. NÃO estabelecer estruturas ou formatos arbitrários incompatíveis com o ecossistema.

7. **Governança e RCF:** inspecionar a GOVERNANÇA e as demais referências normativas existentes, respeitando suas precedências e mecanismos. Com base na compreensão efetiva do PROJETO, criar e integrar o RCF, estabelecendo normas claras, autossuficientes, verificáveis e específicas para seu contexto, responsabilidades, estrutura, scripts, ativos, organização, configurações, metadados, compatibilidade e manutenção. O RCF DEVE distinguir explicitamente código, configuração, ferramentas de terceiros e ativos não programáveis, sem extrapolar o escopo do PROJETO nem contrariar normas superiores.

8. **Execução e preservação:** implementar a estrutura normativa e as adequações necessárias ao objetivo, sem modificar desnecessariamente ativos originais ou ferramentas de terceiros. Preservar integridade, conteúdo, funcionalidades, rastreabilidade e compatibilidade. Não eliminar, substituir ou modificar arquivos sem compreender previamente seus efeitos e sua finalidade.

9. **Git:** manter continuamente a árvore Git limpa, realizando commits e pushes das alterações pertinentes. Respeitar o histórico e as alterações preexistentes, sem descartar trabalho alheio ou incluir indiscriminadamente ativos ignorados no versionamento.

## Resultado esperado

Compreensão efetiva e documentada do PROJETO, seguida da criação e integração de um RCF conforme a GOVERNANÇA, acompanhado das adequações necessárias à sua aplicação.

O resultado DEVE assegurar que:

- O propósito, a estrutura, os scripts e as ferramentas do PROJETO estejam corretamente compreendidos.
- O escopo de desenvolvimento esteja claramente delimitado, sem confusão entre código, configurações e ativos não programáveis.
- A organização do Batocera seja coerente com suas convenções e melhores práticas.
- ROMs, jogos, músicas, BIOS e demais assets sejam adequadamente classificados e organizados, sem desenvolvimento indevido de seu conteúdo.
- `gamelist.xml`, metadados, imagens e demais assets respeitem os padrões aplicáveis.
- Configurações de emuladores e consistência de BIOS sejam contempladas.
- O RCF formalize regras operacionais claras, sustentáveis e verificáveis, preservando a conformidade com a GOVERNANÇA.
- As alterações estejam devidamente versionadas, commitadas e enviadas, com a árvore Git limpa.

**PRIORIDADE ABSOLUTA:** compreender o que o PROJETO realmente é e como funciona antes de reorganizá-lo ou normatizá-lo. Não confundir a presença de ROMs, jogos, BIOS, ferramentas de terceiros e numerosos assets com autorização para desenvolvê-los. O objeto é a engenharia, organização, configuração, integração e governança do ambiente Batocera, preservando integralmente os limites de escopo aqui estabelecidos.


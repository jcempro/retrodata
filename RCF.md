<!-- JeanCarloEM · https://github.com/jcempro/retrodata · MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso e distribuição sob os termos da licença, sem garantia. Referência RCF.md. -->
# RCF do retrodata · Ambiente Batocera

O produto é a organização reproduzível dos dados de usuário, das configurações e dos instrumentos de manutenção de uma instalação Batocera. A unidade de uso é um sistema com jogos iniciáveis, dependências resolvidas, metadados e mídias vinculados. A unidade de mudança inclui todas as referências afetadas, mesmo quando os arquivos pertencem a classes diferentes no Git.

## Autoridade e leitura

[AGENTS.md](AGENTS.md) rege a atuação da IA. Este índice estabelece o domínio global do produto. Os módulos abaixo especializam requisitos, seguidos pelo [guia de uso](README.md), pela memória e pelas demais referências. A [inspeção da base](.ia.rules/state/requests/FT-001/diagnostico.md) registra evidências datadas. Quantidades e defeitos observados não são metas de conformidade.

| Consulta | Módulo responsável | Evidência de aceite |
| --- | --- | --- |
| O que pertence ao produto e como mudar o acervo | [Estrutura e preservação](_RCF/estrutura.md) | Inventário, plano, diferenças e retorno ao estado anterior |
| Como identificar um jogo e associar seus recursos | [Catálogos e mídias](_RCF/catalogos.md) | XML, arquivos, coleções e derivados coerentes |
| O que torna uma entrada executável | [Sistemas, emuladores e BIOS](_RCF/sistemas.md) | Versão, formatos, dependências e teste no alvo |
| Quais operações cada instrumento realiza | [Ferramentas e integridade](_RCF/ferramentas.md) | Entradas, efeitos, falhas e repetição em cópia |

## Decisões globais

**G01.** O projeto DEVE manter a estrutura, a classificação, a configuração e as integrações próprias. NÃO DEVE desenvolver ou modificar internamente ROMs, jogos, firmware, mídia original ou programas de terceiros. Identificar, verificar, relacionar, organizar e configurar esses itens integra o escopo. [PENDENTE-CODIGO]

**G02.** A aplicação DEVE combinar as regras de preservação com os módulos afetados. Em conflito entre convenção estética e requisito de execução comprovado para uma versão, prevalece o requisito do sistema. Sem evidência suficiente, o resultado DEVE indicar a dúvida e preservar o conjunto afetado. [PENDENTE-CODIGO]

**G03.** O aceite DEVE separar integridade estática, funcionamento no alvo e validação humana. Uma regra marcada como pendente descreve o requisito cuja implementação integral ainda carece de prova. O [mapa material](.ia.rules/state/traceability/rcf-map.json) identifica a frente e os artefatos envolvidos. [PENDENTE-CODIGO]

**G04.** Mudança de contrato, comando, compatibilidade ou dependência DEVE manter coerentes esta entrada, o módulo responsável, o README, as provas e a implementação na fase correspondente. Indicador de estado sem evidência atual DEVE ser atualizado ou retirado. [PENDENTE-CODIGO]

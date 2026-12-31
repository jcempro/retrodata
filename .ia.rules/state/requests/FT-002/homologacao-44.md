<!-- JeanCarloEM · https://github.com/jcempro/retrodata · MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso e distribuição sob os termos da licença, sem garantia. Referência RCF.md. -->
# FT-002 · Diagnóstico offline do Windows

A [solicitação](adendo-10.md) estende a [integração de Windows](windows-44.md) com o [procedimento de homologação](../../../../MANUTENCAO.md#homologação-automatizada-do-windows-no-batocera-44). A base em `dev` foi `ad2bf8ad6b`. O requisito W04 trata do diagnóstico. O aceite funcional S03/S07 continua em aberto.

| Evidência | Resultado |
| --- | --- |
| Leitura local de 23 fichas do catálogo, duas passagens | Em 22 casos o encaminhador e o destino conferem com as folhas dos mapas SHA-256. A suspensão de 81459 foi aplicada antes da leitura do jogo. A consulta ao Wine foi omitida no host. |
| Imagem 44 simulada | As sondagens distinguiram conflito de comando, ausência do plugin, versão ou scripts divergentes, erro de hash, mapas ambíguos, prefixo inválido, timeout e falhas combinadas. |
| Histórico sintético | O teste separou ausência de sessão, falha, interrupção, estado anterior ao log, dependências pendentes e tentativa sem DXVK. |
| Preservação | As provas compararam conteúdo e data antes e depois de duas publicações. Também cobriram relatório só no terminal, destino ocupado e falha de escrita. Um bloqueio temporário na renomeação no host exFAT motivou repetição limitada para os erros Windows 5 e 32. |
| Bash real com raízes de teste | O Bash recebeu o launcher por entrada padrão e retornou o caminho do runner artificial sem invocá-lo nem criar prefixo. |
| Suíte local | `python -B -X utf8 -m unittest discover -s tests` executou 46 testes, dos quais 12 são próprios do novo diagnóstico. Ruff conferiu os três arquivos Python alterados. |

O LocalWorker recebeu uma revisão independente em leitura sobre falsos positivos e preservação. As evidências acima são de testes locais. O host de desenvolvimento não acessou o aparelho. A prova no alvo requer o JSON da instalação, a sessão de teste de um jogo confiável e a conferência de controles, áudio, vídeo, saída e persistência em perfil separado. Não versionar os relatórios do aparelho.

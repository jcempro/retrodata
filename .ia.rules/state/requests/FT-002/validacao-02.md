<!-- JeanCarloEM · https://github.com/jcempro/retrodata · MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Uso e distribuição sob os termos da licença, sem garantia. Referência RCF.md. -->
# FT-002 · Segunda rodada de verificação

Os [adendos 06 a 08](registro.md) ampliam a execução a partir de `3944230955` em `dev`. O [guia](../../../../MANUTENCAO.md) contém os comandos. A [primeira medição](validacao.md) continua sendo o histórico de comparação.

## Windows

O [contrato local W01 e W02](../../../../_RCF/sistemas.md) descreve a sintaxe, os argumentos, as duas posições de manifesto e o escopo de cada controle. A inspeção encontrou 23 entradas ativas, todas com arquivo Bash chamando o mesmo `windows.launcher.sh`. Não foi identificado no repositório um despachante de frontend que comprove o comportamento no hardware. A autoria histórica anterior ao primeiro commit dos scripts não foi determinada.

Os 24 scripts passaram em `bash -n` e estão com modo Git `100755`. Um teste lançou o encaminhador com despachante substituto, sem JSON. Outro exercitou uma cópia do launcher com prefixo temporário e Wine simulado. Comprovados diretório do EXE, espaços, asterisco literal, argumento vazio, estado de sucesso e configuração local desativada.

Dos 27 mapas internos vazios encontrados, 22 de jogos ativos receberam somente as folhas verificadas do encaminhador e do EXE. A leitura subsequente confirmou as 22 árvores. Quatro mapas de pastas fora do conjunto de jogos ativos e o do ID 81459 permaneceram intactos. Esses mapas não comprovam integridade integral, procedência ou segurança dos jogos.

**Pendência de segurança local.** O Windows bloqueou a leitura de `LAUNCHER.exe` do ID 81459 com mensagem de possível vírus ou software indesejado. A entrada foi excluída da leitura posterior. Nenhum contorno, execução, autorização de segurança, exclusão ou troca de EXE foi feito. O bloqueio requer análise de procedência e segurança antes de qualquer execução desse jogo. A existência de um caminho não equivale à aprovação do binário.

## Datas e controles

O processamento por fonte, sistema, título, caminho e identificador local trouxe três datas de PC pela Steam e seis do Wikidata com país e plataforma explícitos. A evidência por registro e as revisões consultadas estão em [fontes.json](../../../../config/fontes.json). Os nove dias foram propagados a XML e TXT. A segunda simulação não propôs mudança. Restam 26 datas na fila, sendo 17 de FBNeo, quatro de SNES, duas de PS2 e uma de cada em NES, Mega Drive e PSX. Uma data de outra plataforma, um ano isolado ou dia sem qualificação suficiente não foram promovidos a data da edição.

Os 188 controles avulsos tinham um único controle atual do mesmo sistema e um jogo catalogado confirmado pelo SHA-256 integral. Os antigos foram guardados no lote, um controle teve o nome interno corrigido e a repetição não indicou novas ocorrências. Nenhuma ROM foi renomeada ou excluída.

## FBNeo e PSX

A revisão `a251c76229f1637e433b93e29845039752771b6d` vem da [receita do Batocera 44](https://github.com/batocera-linux/batocera.linux/blob/44/package/batocera/emulators/retroarch/libretro/libretro-fbneo/libretro-fbneo.mk). O DAT contém 8.380 entradas. Seu SHA-256 é `66518d687aba86d4bbe69da1fb89e63493ead30a694cf9b9f4cffa15637dbba1`. A auditoria testou os membros, cruzou nomes, tamanhos e CRC e preservou dúvidas de carregamento. A revisão de referência não substitui a identificação da compilação efetivamente instalada.

| Resultado por pacote | Quantidade |
| --- | ---: |
| Membros exatos, com nome externo divergente | 109 |
| Tamanhos e CRC correspondentes, com divergência nominal interna | 135 |
| Sem conjunto completo ou split identificado pelo índice | 849 |
| Assinatura MVS ou CP2 em arquivo de nome ZIP | 144 |
| Falha de CRC no ZIP de Mslug6 | 1 |
| **Total** | **1.238** |

Dos 109 exatos, 106 correspondem ao conjunto completo do índice e três à parcela própria do split. Há 22 relações de dependência não confirmadas no catálogo desse grupo. A análise local do LocalWorker sugeriu conferir os pais e as BIOS. A associação resultante é feita por script. Nenhuma inferência textual autorizou renomeação. Os 849 incluem dez 7z com CP2. Conjuntos mesclados, diferenças de revisão, arquivos opcionais e caminhos externos de BIOS ainda exigem confronto específico. O relatório local está em `.retrodata-local/fbneo-44-final.jsonl`.

O pacote 7z de PSX passou no teste integral e contém CCD, IMG e SUB. A cópia em `.retrodata-local/psx/` foi verificada por setores, tamanhos, CRC e SHA-256. A repetição reutilizou a cópia conferida. O [perfil PSX](https://wiki.batocera.org/systems%3Apsx) documenta o suporte a CCD. A entrada ativa continua no 7z original até a homologação do conjunto preparado no aparelho.

## Provas e recuperação

A suíte passou em 28 testes com dados efêmeros, inclusive publicação de uma imagem para dois papéis, rejeição de conflitos, recuperação de lote, controle divergente e repetição. A integração com scraper depende de o chamador externo entregar o manifesto. Não foi detectado processo local versionado que permita habilitar o disparo automaticamente.

| Lote local | Conteúdo | Prévia de retorno |
| --- | --- | ---: |
| `bed665ca41a64ba9b7716c3a6c901f4d` | Fontes e catálogos | 7 |
| `d9b1e681863c447684d9f67a68296e31` | Controles | 189 |
| `e50613ba8d6d4df48a3a0f20a8f6ae12` | Mapas de Windows | 22 |

Os três lotes têm marcador de conclusão e passaram na prévia de reversão. Nenhum foi desfeito no acervo. A validação do frontend, da montagem, dos saves, do Wine e da versão dos núcleos permanece aberta. Não houve publicação em `main`.

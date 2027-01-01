# FT-002 · Revisão das 255 pendências de arcade

[Solicitação](adendo-23.md) · [Saldo anterior](arcade-12.md) · [A03](../../../../_RCF/sistemas.md) · [Uso](../../../../MANUTENCAO.md#como-recuperar-apenas-as-pendências)

## Resultado local

| Entradas do catálogo | Antes | Depois |
| --- | ---: | ---: |
| Núcleo padrão | 920 | 939 |
| Núcleo opcional no mini PC | 63 | 80 |
| Aguardam comprovação | 255 | 219 |
| Total | 1.238 | 1.238 |

O saldo inicial foi preservado antes da publicação. Todas as opções das 983 chaves anteriores e as 273 receitas anteriores permanecem iguais. O mapa ficou com 1.019 chaves e 309 receitas. O verificador conferiu 1.027 fontes. Esta etapa comprovou a preparação de arquivos. A partida, os controles, o áudio e a velocidade precisam de homologação no aparelho.

## Montagens acrescentadas

| Núcleo | Entradas | Identificadores do núcleo |
| --- | ---: | --- |
| FBNeo | 6 | fatfurspa, froggermc, gauntlet2pg, rbff2h, stargate, trojanr |
| MAME 2003 Plus | 11 | 3countb, ffightu, goalx3 (2 origens), pulstar, sonicwi3 (2 origens), spiders2, sutapper, tws96, lastblad |
| MAME 0.289 | 2 | crysking, evosocc |
| FBA 2012, opcional | 13 | blkdrgon, blktiger, cscluba, cybotsu, dstlku, diggerma, ddsomu, ddtodu, mshu, sailormnoj, sfau, ssf2u, sfz2a |
| MAME 2000, opcional | 4 | dotrone, mranger, pisces, superg |

São 34 conjuntos distintos em 36 origens. Os dois pares já constavam do catálogo. Nenhum conjunto novo repete um par de núcleo e identificador anterior. Foram usadas 28 montagens com uma origem e oito com duas. A segunda montagem de cada conjunto conferiu os membros contra as respectivas tabelas. Os ZIPs de sessão foram descartados. Tamanhos e datas dos 1.238 arquivos de entrada permaneceram iguais.

## Investigação

- Confronto com os DATs fixados, XML MAME, BIOS, pais e tabelas literais dos drivers. A triagem de fontes públicas conferiu 271 arquivos de drivers do [FBA 2012](https://github.com/libretro/fbalpha2012/tree/0ce31536bef3162fe7e69ff5f555334ec4913cef/svn-current/trunk/src/burn/drv) e 659 do [FBNeo](https://github.com/libretro/FBNeo/tree/a251c76229f1637e433b93e29845039752771b6d/src/burn/drv). A publicação exige os hashes das referências utilizadas. Nenhum jogo, firmware ou núcleo foi baixado.
- Comparação dos ZIPs simples e internos, pais, chips de clone, PROMs pequenas, variantes MVS e CP2, bancos separados, metades invertidas, pares gráficos, intercalação e tamanhos espelhados. Só chegaram ao conversor os rearranjos comprovados. Não se cria conteúdo ausente. Programas extras conflitantes impedem a composição de um clone dividido.
- A inspeção recusou os pais ddsom e sfa2 para os contêineres de ddsomu e sfz2a. A repetição confirmou as variantes corretas. A BIOS da placa [Crystal](https://github.com/mamedev/mame/blob/mame0289/src/mame/misc/crystal.cpp#L566) foi selecionada segundo a [regra do próprio MAME](https://github.com/mamedev/mame/blob/mame0289/src/emu/device.cpp#L275-L292). O MAME ainda pode depender de firmware de dispositivos externos.
- A reconstrução integral preliminar foi bloqueada pela proteção contra perda de chaves. O processamento incremental manteve a base aprovada e recusou substituir rotas antigas. A limpeza de pastas temporárias sofreu bloqueios no Windows e no WSL sobre exFAT. A limpeza agora repete a remoção de diretórios vazios por tempo limitado. A montagem de dstlku foi refeita duas vezes após um bloqueio. As verificações finais usaram os mesmos critérios para as 36 entradas.

## O que continua pendente

O CSV privado `.retrodata-local/arcade-504.csv` mantém as 504 linhas da investigação original. São 223 padrão, 62 condicionais e 219 pendentes. Entre as pendências, 156 indicam componentes a conferir, 56 não têm composição unívoca, seis contêineres MVS continuam sem composição comprovada e uma entrada tem erro de CRC. As comparações individuais de chips no CSV são pistas e podem incluir outra revisão ou BIOS.

- Em Donkey Kong ainda faltam as referências c-2k.bpr, c-2j.bpr e v-5e.bpr no conjunto comparado. Em NAM-1975 o bloco de som disponível não contém os três componentes adicionais requeridos.
- Não há CHD em roms/fbneo. Para os nomes area51, blitz2k, calspeed, ggxxac, kinst, maxforce e redearth há referência a disco no XML consultado. A edição precisa ser identificada antes de associar o disco.
- Não foi localizado o firmware exigido de spc700.rom para ffight2b, bsmt2000.bin para fredmem e ym2413_instruments.bin para realbrk. O erro de CRC em Mslug6 continua no membro ax3004m01.mrom4. Exigir cópia íntegra. Não completar por aproximação.
- Variantes agrupadas e drivers preliminares ou com proteção pendente continuam para revisão. Uma correspondência parcial ou um nome semelhante não bastam. Para reavaliar, obtenha o DAT da revisão instalada e confira os chips originais, BIOS e discos disponíveis.

## Rastreabilidade

Base de trabalho aa24e43156. A03 acrescentou 368 bytes aos 15.957 bytes do módulo, preservando S05, A01 e A02. Implementação e2d402728e, vínculo 8b9fbbfbe3. O mapa em LF passou de 554.290 para 607.884 bytes. O pacote passou de 179.312 para 193.144 bytes. A entrega leva referências, configuração e código. As execuções focadas de conversão, rotas, atualização, perfil de TV, 7z, entrega e implantação cobrem 84 testes por plataforma. Ruff verificou os cinco arquivos Python modificados.

| Artefato | SHA-256 |
| --- | --- |
| Mapa em LF | ed7f897331706618f3bffba02cd305ffefef56a6539aa4067138ba41c4f0feb4 |
| Relatório local rotas-44.json | 9020b8f3f0e6e8a1fc4f7a88a168b6bca9a5be12dfcb5d48c309c209e72d8c4c |
| Pacote retrodata44.pyz | e9b03c5aee272b1f2875e52f20cedf1630e68d133edc8c6aeae85631c815cf32 |
| CSV local | 291dd7d87839ee9247a5ad52f65f96ce4bf8bf0e1f42da7afb98dacca9aaa145 |

## Conferência independente

O LocalWorker executou `scripts/saldo_arcade.py` em leitura no job `d4d08bad-a1c0-45cc-9434-6562f3b92b56`, sem inferência. Saída 0 e hash do pacote iguais aos da reprodução local. Confirmou as 1.019 chaves, 309 receitas e 1.027 fontes. Entre as 734 entradas anteriores à primeira revisão, confirmou 716 padrão e 18 condicionais. As demais 504 coincidiram com os grupos do CSV. A conferência recebeu Q8S 10/10 após comparação desses resultados, sem avaliar jogabilidade.

Na captura do Worker, dev estava seis commits à frente da referência local origin/dev e havia edições nos três guias. A captura antecedeu o commit de documentação 2a4cc2e195. A sincronização de governança v0.1.31 ocorrida em paralelo foi preservada. A diferença para o remoto af2fa23254 contém apenas o escopo desta solicitação.

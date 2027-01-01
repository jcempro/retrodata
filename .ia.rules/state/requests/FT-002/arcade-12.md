<!-- JeanCarloEM · https://github.com/jcempro/retrodata · MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia. Referência RCF.md. -->
# FT-002 · Saldo dos 504 casos de arcade

[Adendo 12](adendo-12.md) · [Base anterior](tv-arcade.md) · [A02](../../../../_RCF/sistemas.md) · [Procedimento](../../../../MANUTENCAO.md#composição-e-saldo-do-adendo-12). Base 2c7eefeb49, implementação 4f170b0a79, sincronização 3bcc7290d4.

## Cobertura local

| Entrada no catálogo | Padrão x86_64 | Núcleo adicional | Sem rota | Total |
| --- | ---: | ---: | ---: | ---: |
| Pendências do adendo 12 | 204 | 45 | 255 | 504 |
| Associações anteriores | 716 | 18 | 0 | 734 |
| Total | 920 | 63 | 255 | 1.238 |

As 249 associações novas abrangem 146 FBNeo, 51 MAME 2003 Plus, sete MAME 0.289, 39 FBA 2012 e seis MAME 2000. Dez das 39 de FBA são atalhos para CP2 idênticos já catalogados. São contagens de entradas, não de títulos distintos. Oito das 39 vêm de ZIPs convencionais. Entre os contêineres MVS, 86 de 115 produziram composição integral. O cache gráfico foi confrontado com chips de uma segunda fonte local de Sonic Wings 2. O cálculo usa tabelas de componentes opcionais derivadas dos drivers FBNeo da mesma revisão do DAT. Foram verificadas 13 BIOS avulsas. Nove novas rotas usam pacotes de placa legados e três usam QSound local.

As 734 chaves e todas as opções anteriores permaneceram presentes. Das 42 rotas anteriores com MAME 2000 em primeiro lugar, 24 receberam preferência por um núcleo padrão. São 273 receitas por SHA-256, das quais 79 consultam duas fontes. A seleção respeita os [núcleos do Batocera 44](https://github.com/batocera-linux/batocera.linux/blob/44/package/batocera/core/batocera-system/Config.in#L1146-L1186), a [resolução da biblioteca e do arquivo de informações](https://github.com/batocera-linux/batocera.linux/blob/44/python-src/batocera-launch-libretro/batocera_launch_libretro/core.py) e o [caminho de ROMs do núcleo MAME](https://github.com/batocera-linux/batocera.linux/blob/44/python-src/batocera-launch-libretro-mame/batocera_launch_libretro_mame/command.py).

## Critérios e lacunas

A segunda passagem confrontou o [FBNeo](https://github.com/libretro/FBNeo/tree/a251c76229f1637e433b93e29845039752771b6d), os DATs legados, o [XML MAME 0.289](https://github.com/mamedev/mame/releases/tag/mame0289) e tabelas literais CPS1 e CPS2 de [FBA 2012](https://github.com/libretro/fbalpha2012/tree/0ce31536bef3162fe7e69ff5f555334ec4913cef). Não se deduz identidade de uma extensão. Identificadores ajudam a separar variantes completas. As fontes adicionais precisam fornecer os componentes específicos da variante selecionada. O programa descarta colisões, inclui tabelas pequenas quando disponíveis e verifica SHA-1 quando declarado. O segundo ensaio recusou perder candidatos preliminares do primeiro. Os dois arquivos experimentais ficaram em reserva local e a comparação definitiva usou a base publicada com 734 chaves.

O retorno 3 mantém a revisão ativa. Das 255 pendências, 217 vieram do grupo sem composição única, 29 de MVS, sete de CP2, uma de membros repetidos ou aninhados e uma de CRC inválido em `Mslug6 [37441].zip`, membro `ax3004m01.mrom4`. Não há CHD em `roms/fbneo`. O XML atual aponta disco para sete nomes, incluindo Area 51, Killer Instinct e Max Force. A variante precisa ser comprovada antes de associar o disco. Os três CHDs em BIOS são de Macintosh. Há ainda casos com firmware de dispositivo externo não localizado, como `spc700.rom` de CRC 44bb3a40 para ffight2b e `bsmt2000.bin` de CRC c2a265af para fredmem. O CSV oferece comparações de componentes para 198 entradas pendentes. Não substituir ROM, BIOS, disco, paleta ou programa por um arquivo parecido. Nenhum jogo, firmware ou núcleo foi baixado. O [guia de arcade do Libretro](https://docs.libretro.com/guides/arcade-getting-started/) explica as relações de versão e parentesco.

## Evidência e continuidade

72 testes aprovados. Ruff aprovou seis arquivos. Em 18 sessões isoladas com originais locais e núcleos simulados, os ZIPs e auxiliares foram confrontados por conteúdo e retirados ao sair. Os 28 originais dessas amostras conservaram SHA-256 e data de modificação. Não houve partida de jogo. A imagem x86_64 com os dois núcleos adicionais não foi compilada. Testar a instalação, a seleção real, áudio, controles, desempenho, saída e saves no aparelho. Não incorporar à main antes do aceite.

| Artefato | SHA-256 |
| --- | --- |
| Retrato base-504.json | 05366b6736aaaf564c44fe41b7492d6ed9ad35348873d544de0d814461349c8e |
| Mapa arcade-44.json em LF | af2fbf51c7343a0735fd98c2d03127a28ee1fc8152fc90372cfcd0446a96399f |
| Relatório local arcade-504.csv | 540c3d4cd6b71456bcc3bbf18d8ed4dd38f52c3abcfca985e987a5766a1724a0 |
| Instalador local retrodata44.pyz reproduzido duas vezes | d2af96b7a7f1872454ce74c0ab5075e96a545bb9907f34063512b0d0287e79af |

O Supervisor reteve a decisão sobre a segurança das montagens e a cobertura do catálogo. A triagem utiliza sondas e cálculos determinísticos sobre gigabytes de dados locais. O LocalWorker executou a conferência em leitura por solicitação expressa, sem inferência e sem rede. O job `de44cfca-69c4-49c7-9fcd-47973b2d0693` executou o verificador com saída 0, 983 chaves, 273 receitas e 994 fontes. O estado Git determinístico indicou dev sincronizada com origin/dev, sem modificações. Não cabia commit ao verificador.

O Supervisor confirmou os quatro arquivos do instalador contra 8613290618, os hashes do instalador e do CSV, as 504 entradas distintas do relatório contra o retrato inicial e o XML e a preservação de todas as opções das 734 chaves anteriores. A contagem independente das fontes do mapa confirmou 994. Q8S registrado em 10/10 para esta unidade de conferência. A homologação dos jogos e a resolução do saldo permanecem abertas. A interface do agente não expõe compactação nativa sob demanda para N7C.

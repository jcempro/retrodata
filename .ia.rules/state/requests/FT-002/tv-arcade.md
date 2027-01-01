<!-- JeanCarloEM · https://github.com/jcempro/retrodata · MPL-2.0 https://www.mozilla.org/MPL/2.0/ · Sem garantia. Referência RCF.md. -->
# FT-002 · TV e arcade no 44

[Adendo 11](adendo-11.md) · [Requisitos V01 e A01](../../../../_RCF/sistemas.md) · [Instalação e reversão](../../../../MANUTENCAO.md#tv-e-arcade-no-batocera-44). A extensão ao final do módulo de sistemas conserva os requisitos anteriores e separa a configuração da validação física. Base local 769308eeba. Material 332773bab4.

## Vídeo

A primeira foto mostra Area 51 no canto inferior esquerdo, com a moldura em outra escala. Isso é compatível com divergência de resolução ou área de desenho. A foto não identifica a saída HDMI nem a configuração efetiva do aparelho. A base já trazia es.resolution no arquivo do usuário, desativação global de shader e driver gl obrigatório. Faltavam limite para os jogos e ajuste específico da proporção do PCSX2. O perfil remove as duas imposições que impediam filtros Slang, desativa molduras e saneia dimensões de janela e viewport nos escopos conhecidos.

A [troca de modo](https://github.com/batocera-linux/batocera.linux/blob/44/python-src/batocera-launch/batocera_launch/devices/video.py) mede a saída após a seleção. [Xorg](https://github.com/batocera-linux/batocera.linux/blob/44/package/batocera/core/batocera-resolution/scripts/resolution/batocera-resolution.xorg) e [Wayland](https://github.com/batocera-linux/batocera.linux/blob/44/package/batocera/core/batocera-resolution/scripts/resolution/batocera-resolution.wayland-labwc) reconhecem o limite. A [configuração de inicialização](https://wiki.batocera.org/display_issues) controla a resolução do menu. O [gerador do PCSX2](https://github.com/batocera-linux/batocera.linux/blob/44/python-src/batocera-launch-pcsx2/batocera_launch_pcsx2/emulator.py) separa escala interna, aspecto e tela cheia. Os [requisitos do PCSX2](https://pcsx2.net/docs/setup/requirements/) variam conforme a carga de cada jogo. O modelo exato do i3, a GPU, o número de canais de memória, a sustentação térmica e a taxa das TVs ainda não foram medidos.

A [seleção do Libretro](https://github.com/batocera-linux/batocera.linux/blob/44/python-src/batocera-launch-libretro/batocera_launch_libretro/emulator.py) associa glcore a Slang. A [receita do Batocera](https://github.com/batocera-linux/batocera.linux/blob/44/package/batocera/emulators/retroarch/shaders/slang-shaders/slang-shaders.mk) fixa os presets [xBRZ 2×](https://github.com/libretro/slang-shaders/blob/c2f3c5b0ce8c5e7e3ed9d885a924f85712cb38a0/edge-smoothing/xbrz/2xbrz-linear.slangp) e [Anime4K](https://github.com/libretro/slang-shaders/blob/c2f3c5b0ce8c5e7e3ed9d885a924f85712cb38a0/sharpen/Anime4k.slangp). Três e quatro passes respectivamente, sem novo pacote de terceiros. A escolha de quatro jogos ilustrados é experimental. No [Steam](https://github.com/batocera-linux/batocera.linux/blob/44/python-src/batocera-launch/batocera_launch/emulators/steam.py), o próprio jogo ainda controla opções gráficas internas.

## Arcade

O [Libretro](https://docs.libretro.com/guides/arcade-getting-started/) descreve a associação da máquina pelo nome curto. Os nomes com títulos e IDs explicam a mensagem da segunda foto em conjuntos identificados. O [FBNeo](https://docs.libretro.com/library/fbneo/) aceita a BIOS no diretório de sistema. Todas as nove entradas de config/bios-44.json conferiram localmente. Os DATs vieram das revisões fixadas nas receitas de [FBNeo](https://github.com/batocera-linux/batocera.linux/blob/44/package/batocera/emulators/retroarch/libretro/libretro-fbneo/libretro-fbneo.mk), [MAME 2003 Plus](https://github.com/batocera-linux/batocera.linux/blob/44/package/batocera/emulators/retroarch/libretro/libretro-mame2003-plus/libretro-mame2003-plus.mk) e [MAME 2000](https://github.com/batocera-linux/batocera.linux/blob/44/package/batocera/emulators/retroarch/libretro/libretro-imame/libretro-imame.mk). Nenhuma BIOS ou ROM foi baixada.

| Resultado local | Entradas |
| --- | ---: |
| FBNeo como primeira rota | 322 |
| MAME 2003 Plus como primeira rota | 370 |
| MAME 2000 como primeira rota | 42 |
| Sem composição completa unívoca nos três DATs | 339 |
| Cabeçalho MVS ou CP2 no lugar de ZIP | 144 |
| Arquivo MVS ou CP2 dentro do pacote | 10 |
| Membros aninhados ou repetidos | 10 |
| Falha de CRC em Mslug6 [37441].zip | 1 |
| Total | 1.238 |

Das 734 rotas calculadas, 585 oferecem mais de um núcleo candidato. Sete dependem de pai externo. O mapa permaneceu com SHA-256 78a6de178d8a717bfe9e998138236f6e07ddf7aa1fb34bc67786a587ecc10e17 na segunda varredura. O relatório local rotas-44.json inclui todas as entradas. O retorno 3 registra a cobertura parcial.

## Provas e limites

60 testes passaram com Python, inclusive aplicação repetida, reserva, reversão, edição concorrente, sobreposição, filtros, plano por jogo, diagnóstico e pacote reprodutível. Ruff aprovou cinco arquivos Python. A simulação adicional de oito rotas com cópias reais, núcleos simulados, pais e BIOS verificou a integridade e as datas de 13 arquivos. Não houve execução de jogos. Permanecem pendentes a identificação dos componentes ausentes ou incompatíveis e a validação no aparelho de versão, núcleos, firmware, temperatura, velocidade, enquadramento, áudio, controles, retorno e saves. A instalação local do Batocera não está montada nesta máquina Windows.

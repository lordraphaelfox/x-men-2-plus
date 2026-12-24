# X-Men 2 Plus

[English](README.md) | **Português**

Um mod de X-Men 2: Clone Wars para Mega Drive. Dá para trocar de X-Men no meio da fase, a imagem é widescreen, o jogo salva e os personagens se movem mais rápido. Versão 0.19 beta.

![O raio do Cyclops atravessando a imagem de 400 pixels](imagens/tela-larga.png)

**[Baixe o mod (x-men-2-plus.bps)](../../raw/main/patches/x-men-2-plus.bps)**

**O mod foi feito para o núcleo Genesis Plus GX Wide do RetroArch, com CPU Speed em 500%.** É essa a configuração para usar. Em [Como jogar](#como-jogar) está onde mudar.

O arquivo tem 19 KB e guarda só as mudanças. Para jogar, você precisa da sua própria ROM de X-Men 2: Clone Wars.

Este é o meu quarto mod, depois do [Urban Strike Plus](https://github.com/lordraphaelfox/urban-strike-plus), do [Zero Tolerance Plus](https://github.com/lordraphaelfox/zero-tolerance-plus) e do [The Immortal Plus](https://github.com/lordraphaelfox/the-immortal-plus).

- [O que há de novo na 0.19](#o-que-há-de-novo-na-019)
- [O que o mod muda](#o-que-o-mod-muda)
- [Como aplicar o mod](#como-aplicar-o-mod)
- [Como jogar](#como-jogar)
- [O que ainda falta e o que pode dar errado](#o-que-ainda-falta-e-o-que-pode-dar-errado)
- [Como o mod foi feito](#como-o-mod-foi-feito)
- [As ferramentas](#as-ferramentas)
- [Como montar o mod a partir do código](#como-montar-o-mod-a-partir-do-código)
- [Créditos e licença](#créditos-e-licença)

## O que há de novo na 0.19

Isto mudou desde a 0.17.

- **Dá para segurar o botão de troca antes da hora.** Segure enquanto pisca por causa de um golpe, ataca ou está no ar, e os rostos abrem assim que a troca for liberada. Soltar antes cancela.
- **A câmera espera mais quando você agacha.** Ela leva um segundo para olhar para baixo, e antes levava meio. Cada ataque recomeça a contagem. Agachar para desviar de um tiro não faz mais a imagem pular.
- **O Magneto mira com a câmera.** Segure A ou B e uma direção, e a câmera olha para lá. Quando ele voa para cima ou para baixo, ela fica olhando até ele mudar de direção ou pousar.
- **Segure para baixo durante a queda** e a câmera mostra o que tem embaixo, com qualquer X-Men.
- **Bordas pretas no final e nos créditos.** As laterais do widescreen repetiam pedaços do texto, espelhados.

E isto mudou entre a 0.14 e a 0.17.

- **A última fase não trava mais a tela com dois jogadores.** Na 0.14 a imagem podia parar de 8 segundos a um minuto na entrada, conforme a velocidade de CPU. A culpa era do mod.
- **O X-Men que entra não some mais atrás do cenário.** Depois de uma troca, de uma morte ou da entrada do jogador 2, o novo podia andar por trás de paredes e máquinas até o fim da fase, em sete delas. A troca perdia uma marca que a fase dá ao jogador.
- **O Magneto voa com o C.** Pule, aperte C de novo no ar e segure.
- **A bola de energia do Magneto atravessa a tela.** Ela anda enquanto você segura o A e explode quando você solta, ou na borda da imagem. Agora também sai no ar.
- **O widescreen liga sempre.** Com o Frameskip do núcleo em auto, o jogo podia começar em 4:3 e com lixo nas laterais.
- **Mais leve para o emulador.** Com a CPU em 500%, cada quadro leva de 29 a 44% menos tempo para emular. Medi no meu PC.

Para atualizar, aplique o `.bps` novo na ROM original, e não numa que já tenha o mod.

## O que o mod muda

### A equipe

- **Troca de X-Men a qualquer hora.** Fique meio segundo parado, segure o botão e uma fileira de rostos abre no alto da tela. A tela de seleção entre as fases saiu.
- **Sem vidas.** Cada X-Men tem a própria energia, que vale para os dois jogadores. Quando um morre, você escolhe outro. Quando morrem todos, a fase recomeça com a equipe inteira de volta. Passar de fase também traz todo mundo de volta.
- **O Magneto** entra depois de Avalon, como no original.
- **O jogador 2 entra em qualquer fase** apertando START e sai pelo menu de pausa. No original ele só podia entrar na Sibéria ou na tela de seleção.
- **O DNA de vida cheia** também revive o X-Men que morreu primeiro.

![A fileira de rostos, com a Psylocke em jogo](imagens/troca.png)

### Imagem e velocidade

- **Widescreen.** São 400 pixels no núcleo Genesis Plus GX Wide, com inimigos, placar e chefes ajustados. A mesma ROM roda em 4:3 no núcleo comum.
- **Câmera nova.** Ela mostra mais do lado para onde você está virado. Segure para cima ou para baixo para olhar, no chão ou caindo, e nas quedas longas ela desce na sua frente.
- **Dois jogadores a 60.** O original atualiza o jogo 30 vezes por segundo com dois jogadores. Aqui são 60, na mesma velocidade de jogo. Quando a CPU não dá conta, ele volta a 30 por um tempo.
- **Sprites quebrados com overclock, corrigidos.** Acima de 300% de CPU, o original podia mandar para a tela uma lista de sprites pela metade.

### Movimento

- **Esquiva.** O Y, no controle de 6 botões, pula para trás. No de 3 botões, dois toques na mesma direção dão um arranque para a frente. Nos dois casos você fica invencível por um instante.
- **Pulo.** Um toque curto dá um pulo curto. Dá para pular logo depois de sair da beirada, e apertar C pouco antes de pousar também vale.
- **Pulo duplo** em qualquer ponto do ar para Nightcrawler, Psylocke e Wolverine.
- O ataque pode ser cortado com um pulo ou andando, e todo mundo chega mais cedo à velocidade máxima.

### Poderes e equilíbrio

| X-Men | O que mudou |
|---|---|
| Beast | dano dobrado |
| Cyclops | carrega duas vezes mais rápido, e o raio vai até a borda da tela ou a primeira parede |
| Gambit | carrega duas vezes mais rápido, pula 25% mais alto e ganhou de volta uma animação de espera que o original nunca mostra |
| Nightcrawler | se teleporta através de paredes e pisos, e volta para o chão seguro se ficar preso |
| Psylocke | pula 25% mais alto, e a espada tira 3 de energia em vez de 2 |
| Wolverine | se cura 4 vezes mais rápido, até as mesmas 3 barras |
| Magneto | pula 25% mais alto, voa em 8 direções enquanto você segura um segundo C no ar, e a bola de energia vai até a borda da tela |

O DNA grande dá 4 barras em vez de 3. O Tusk tem metade da energia. As portas elétricas da primeira fase da Sentinela ficam mais tempo abertas. Para chegar ao clone secreto do Magneto, na última fase, basta atravessar a parede.

### Save

O jogo salva no começo de cada fase depois da Sibéria, num slot só. Para voltar a ele, pause na Sibéria, com um jogador, e aperte A, B ou C em CONTINUE. Se você jogar a Sibéria até o fim, é um jogo novo, e ele grava por cima do antigo na fase seguinte.

## Como aplicar o mod

Você vai juntar dois arquivos: a sua ROM e o `.bps` deste repositório. A ROM tem que ser esta:

| | |
|---|---|
| Nome | X-Men 2 - Clone Wars (USA, Europe) |
| Tamanho | 2 MB (2.097.152 bytes) |
| CRC32 | `710BC628` |
| MD5 | `b687660446f6e49dfd465cd0ef9f0bc3` |
| SHA-1 | `61409e6cf6065ab67d8952b891d8edcf47777193` |

O resultado tem 2.162.688 bytes, CRC32 `8C8BA9D1` e MD5 `fb536a526f01f74d15a384ebc452fbe0`. Por favor, não peça a ROM nas Issues. Ela não está aqui e não vai estar.

### No navegador

1. Baixe o [x-men-2-plus.bps](../../raw/main/patches/x-men-2-plus.bps).
2. Se a sua ROM estiver num `.zip`, extraia antes.
3. Abra o [Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/).
4. Em **ROM file**, escolha a sua ROM.
5. Em **Patch file**, escolha o `.bps`.
6. Clique em **Apply patch** e guarde o arquivo que ele baixar. Esse é o jogo com o mod.

Se der erro de checksum, a sua ROM não é a da tabela. Compare o CRC32.

### No Windows, com o Flips

1. Baixe o [Flips](https://github.com/Sir-Walrus/Flips) e abra.
2. Clique em **Apply Patch**, escolha o `.bps` e depois a ROM.
3. Salve com outro nome, para não perder a ROM original.

## Como jogar

Eu jogo no [RetroArch](https://www.retroarch.com/) com o núcleo **Genesis Plus GX Wide**. Outros emuladores e o console de verdade não foram testados.

1. No RetroArch, vá em **Online Updater > Core Downloader** e baixe o Genesis Plus GX Wide.
2. Abra a ROM com esse núcleo.
3. Nas opções do núcleo, ponha **CPU Speed** em **500%**.

A 500% e a 400%, os testes mantêm 60 atualizações por segundo nas 23 fases, com um ou dois jogadores. A exceção é uma queda de cerca de um segundo numa fase da fábrica de clones. A 100% o jogo roda, mas pode ficar lento nas fases mais pesadas. O original também fica.

| Botão | O que faz |
|---|---|
| Segurar Z (6 botões) ou START (3 botões) | abre a fileira de rostos. Esquerda e direita escolhem, soltar confirma |
| Toque no START | pausa |
| Y (6 botões) | esquiva para trás |
| Dois toques na mesma direção (3 botões) | arranque para a frente |
| C de novo no ar, segurado, com o Magneto | voa |
| Segurar A com o Magneto | bola de energia. Soltar faz explodir |
| START no controle 2 | entra o jogador 2 |

A troca só abre depois de meio segundo no chão sem andar, atacar ou carregar poder, e nunca enquanto você pisca por causa de um golpe. Se você segurar o botão antes, os rostos abrem quando a espera acabar. Logo depois de uma troca dá para trocar de novo, desde que você não tenha feito nada.

Com dois jogadores, os rostos do segundo abrem embaixo. Cada X-Men só pode estar com um jogador.

![Psylocke e Wolverine em Bani Maza](imagens/coop.png)

## O que ainda falta e o que pode dar errado

- O que mudou na 0.18 e na 0.19 foi conferido pelos testes automáticos. O que mais precisa de gente jogando é a partida de dois.
- Na fuga do complexo das Sentinelas, se o Nightcrawler voltar por teleporte para trás de uma barreira que já fechou, os outros X-Men não passam. A contagem acaba e a fase recomeça.
- Em cenas cheias, a imagem larga mostra mais sprites, e alguns piscam.
- O sorteio do X-Men na Sibéria depende do save. Se o seu emulador não guardar o arquivo de save, vai sair sempre o mesmo ao ligar o jogo.
- Os testes não sobem a pé a torre da última fase. Eles põem o X-Men na frente de cada clone.

Achou outra coisa? Abra uma [Issue](../../issues) com o emulador, o núcleo, a fase, o X-Men e o que aconteceu. Se quiser mexer no código, mande um pull request.

## Como o mod foi feito

Eu não sou programador. Como os outros mods, este é um experimento com IA. Não quero ganhar dinheiro com ele. Quero trocar conhecimento e dividir a diversão com quem jogou esses jogos.

O Claude escreveu o código, pelo Claude Code. Eu decidi como o jogo devia ser, joguei e disse o que estava errado.

### Os números

| | |
|---|---|
| Tempo até a versão 0.14 | 2 dias, 14 e 15 de dezembro de 2026 |
| Conversas com o Claude até a 0.14 | 12, contando a que publicou |
| Código do mod | 5.933 linhas de assembly, fora o que os scripts geram |
| Testes automáticos | 24 |

### 1. Alguém já tinha mapeado o jogo

O crabsmack publicou [uma disassembly completa](https://github.com/crabsmack/xmen2disasm) do jogo, com 3.621 funções com nome, e [um port para PC](https://github.com/crabsmack/xmen2-pc) com notas que listam cada lugar em que a largura da tela importa. Isso poupou dias. O código do mod é nosso, mas foi escrito com esse mapa aberto do lado.

### 2. O defeito que só aparece com overclock

Com a velocidade de CPU do emulador no alto, os sprites saíam quebrados. Para achar o motivo, o Claude rodou a mesma fase com os mesmos botões em várias velocidades e comparou memória e imagem, passo a passo. De 100% a 300% era tudo igual. A 400%, metade das telas da Sibéria saía diferente.

O jogo espera o intervalo entre dois quadros perguntando ao chip de vídeo. A interrupção que manda os sprites vem um pouco depois. Com a CPU mais rápida, o jogo começa a refazer a lista de sprites antes de ela ser enviada. Agora ele espera a interrupção terminar.

### 3. O que eu achei jogando

- **Sempre o Gambit.** A Sibéria devia começar com um X-Men sorteado, e para mim só saía o Gambit. O original sorteia por um contador que varia no console, mas no emulador dá o mesmo número toda vez que liga. Agora o sorteio muda com um número guardado no save.
- **O raio do Cyclops parecia uma escada.** O raio comprido repete o pedaço do meio do desenho, e cada cópia saía um pouco mais alta ou mais baixa que a anterior.
- **"Todos pulam menos."** O pulo variável cortava apertos normais. Agora só corta um toque curto mesmo.
- **Preso depois do primeiro chefe da Sentinela.** Eu tinha posto o Nightcrawler atrás do chefe e culpei o teleporte. Era a câmera. O original desliga a câmera quando o último X-Men morre, porque a fase vai recarregar. No mod você volta na mesma fase, e ela ficava desligada.

Esse último virou uma varredura pelas 23 fases, com um robô que joga, morre e troca. Ele achou outros lugares que contavam com essa recarga, e eles foram corrigidos. Achou também um defeito do original: a Deathbird podia subir depois de um mergulho baixo e não voltar nunca mais.

As lições dos quatro mods estão em [docs/licoes.md](docs/licoes.md). O método para mudar um jogo sem o código-fonte está no [README do Urban Strike Plus](https://github.com/lordraphaelfox/urban-strike-plus/blob/main/README.pt-BR.md#como-o-mod-foi-feito). As instruções que o Claude lê neste projeto estão no [CLAUDE.md](CLAUDE.md).

## As ferramentas

Feitas para este projeto, na pasta [ferramentas](ferramentas).

| Ferramenta | O que faz |
|---|---|
| `mdtest.py` | Roda o jogo sem janela, aperta botões, lê a memória e salva a tela |
| `mdtrace.py` | Mostra que código escreve num endereço e que partes rodam |
| `mdghidra.py` | Comanda o Ghidra pela linha de comando |
| `mdpatch.py` | Monta o código novo, aplica na ROM, gera o `.bps` e roda os testes |
| `mdis.py` | Mostra as instruções de um trecho da ROM |
| `mdpar.py` | Acha funções iguais em dois jogos |
| `mdtool.py` | Lê o header da ROM, corrige o checksum, compara arquivos e exporta gráficos |

Feitas por outras pessoas, e sem elas não haveria mod.

- [xmen2disasm](https://github.com/crabsmack/xmen2disasm) e [xmen2-pc](https://github.com/crabsmack/xmen2-pc), do crabsmack: o mapa do jogo
- [Genesis Plus GX](https://github.com/libretro/Genesis-Plus-GX) e [Genesis Plus GX Wide](https://github.com/libretro/Genesis-Plus-GX-Wide): emulação
- [MAME](https://github.com/mamedev/mame): depuração
- [Ghidra](https://github.com/NationalSecurityAgency/ghidra) e [ghidra_sega_ldr](https://github.com/lab313ru/ghidra_sega_ldr): engenharia reversa
- [AS](https://github.com/flamewing/asl-releases): assembler
- [Flips](https://github.com/Sir-Walrus/Flips) e [Rom Patcher JS](https://github.com/marcrobledo/RomPatcher.js): patches

A lista completa está em [docs/ferramentas.md](docs/ferramentas.md). O que a gente descobriu dentro do jogo está em [NOTAS.md](projetos/x-men-2/NOTAS.md).

## Como montar o mod a partir do código

Você só precisa disto para mexer no código. Precisa de Windows, Python 3.10 ou mais novo e git.

1. Baixe as ferramentas.

   ```powershell
   powershell -ExecutionPolicy Bypass -File ferramentas\setup.ps1 asl flips mame libretro
   pip install pillow numpy
   ```

2. Ponha a sua ROM em `roms\X-Men 2 - Clone Wars (USA, Europe).bin`.

3. Gere os arquivos que têm dados do jogo. Eles não estão no repositório. Estes scripts tiram tudo da sua ROM.

   ```powershell
   python projetos\x-men-2\patch\gerar_raio.py
   python projetos\x-men-2\patch\gerar_titulo.py
   python projetos\x-men-2\patch\gerar_rostos.py
   python projetos\x-men-2\patch\gera_bolsoes.py
   ```

4. Monte e teste.

   ```powershell
   python ferramentas\mdpatch.py projetos\x-men-2 --testar
   ```

O jogo sai em `projetos\x-men-2\build\x-men-2-plus.bin`, com o CRC32 do resultado dado acima.

## Créditos e licença

Mod de SteveMauCarater, 2026, com código escrito pelo Claude, da Anthropic.

- **crabsmack**, pela [xmen2disasm](https://github.com/crabsmack/xmen2disasm) e pelo [xmen2-pc](https://github.com/crabsmack/xmen2-pc) (MIT): o mapa do jogo, a lista dos lugares que dependem da largura da tela e o valor que traz de volta a animação de espera do Gambit. Os nomes das funções em `simbolos.inc` vêm de lá, junto com [o aviso da licença](projetos/x-men-2/LICENSE-xmen2disasm).
- **BillyTime! Games**, pelo [X-Men 2 SRAM - Wall Warp](https://www.romhacking.net/hacks/8110/): o ponto do código de colisão que deixa o Nightcrawler atravessar paredes.

O mod, os textos e as imagens que são meus estão sob [CC BY-NC-SA 4.0](LICENSE). Você pode modificar e republicar, com crédito e sem vender. As ferramentas da pasta `ferramentas` estão sob [MIT](ferramentas/LICENSE).

X-Men 2: Clone Wars foi feito pela Headgames e publicado pela Sega em 1995. Na tela de título, o crédito do mod entrou na linha que citava a Headgames, então o dela fica aqui. Este projeto não tem ligação com ela, nem com a Sega, nem com a Marvel.

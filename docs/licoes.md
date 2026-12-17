# Lições aprendidas

Do primeiro mod (Urban Strike 2P, dez/2026). Cada lição custou uma falha real;
os detalhes do jogo estão em `projetos/urban-strike/NOTAS.md`.

## Engenharia reversa

- **Conclusão de "nunca usado" vem de execução, não de leitura estática.** Achei
  uma troca de personagem no meio da missão "sem uso" porque nenhum código
  preenchia o ponteiro; 60 minutos de jogo aleatório mostraram a troca de
  aeronave acontecendo. Antes de afirmar que um caminho não roda, cubra-o com
  jogo (cobertura do mdtrace ou resistência no mdtest).
- **Variável de tela engana.** `$FF05D7` parecia "modo de jogo" e valia 13 na Baja;
  `$FF470A` = 1 vale para o menu *e* para a tela de status. Escolha marcadores
  conferindo em várias telas e campanhas, e prefira o que a própria rotina
  grava ao entrar (menu: `$FF470A = 1` gravado em $1F40).
- **O jogo pode ter a mecânica pronta.** A auto-mira já calculava velocidade e
  duração até o alvo; o tiro do P2 foi um alvo falso entrando nesse caminho.
  Antes de escrever física nova, procure o caminho do jogo que já faz quase o
  mesmo e entre nele.
- **Leia o caminho inteiro do objeto até o fim**, não só o nascimento: o
  projétil termina por altura do terreno, não por duração, e o terreno só é
  recalculado no voo em alguns mapas (bit 7 de `$FF1056`). Isso apareceu só
  depois de medir trajetórias quadro a quadro.

## Patch

- **Tela preta no boot depois do patch = proteção.** Urban Strike confere uma soma
  de 32 bits da ROM e o "fim da ROM" do header. `mdtrace --trace` no quadro
  travado mostra o laço; `[protecao] soma32` e `fim_header = manter` resolvem
  sem desligar a proteção.
- **Gancho sobre instrução que não é chamada**: `hookjmp` para trechos sem `rts`
  próximo; o relatório do `mdpatch` mostra o que foi coberto. Leia sempre.
- **Entrada vinda do hardware precisa de plausibilidade.** Porta 2 vazia, em
  alguns emuladores, lê "tudo apertado" e travou a tela nova. Cima+baixo ou
  esquerda+direita juntos = controle ausente.
- **Visibilidade com folga.** A mira sumia 1 quadro quando o jogo atrasava
  (exigia atualização no quadro anterior); tolerância de 8 quadros resolveu.
  Qualquer "mostrar só se atualizado agora" precisa tolerar quadros de atraso.

## RAM do mod

- **"Nunca foi diferente de zero" não prova nada**: o jogo escreve zeros. O
  Urban Strike zera, em momentos diferentes: blocos ao começar a missão, um bloco
  ao trocar de aeronave e quase toda a RAM ao recomeçar o ciclo da demonstração.
- **Procedimento**: achar as rotinas que zeram RAM (`mdtrace --bp` nelas, ver
  A1/D0); escolher fora delas e sem referência no código (`mdghidra faixa`);
  medir o fundo da pilha em todas as fases (`mdtrace --minimo`); e só então
  confirmar com **sentinelas** (bytes livres da área cheios de um padrão,
  conferidos em resistência longa em todas as fases). O lugar mais seguro
  costuma ser ao lado dos poucos bytes que o próprio jogo preserva.
- Inicialize com número mágico; variáveis voláteis, refaça na entrada do menu.

## Testes

- **Artefato de medição primeiro.** Metade dos "bugs" dos testes longos era do
  teste: amostra no meio da remontagem da tabela de sprites (quadro do jogo não
  concluído), objeto de projétil reaproveitado emendando trajetórias, objetos
  que não são projéteis apontando para a arma, endereços de estrutura fixos que
  mudam por fase. Antes de corrigir o mod, prove que a medição está certa.
- **Defasagem não é bug.** Jogos que pulam quadros quando a CPU aperta defasam
  a simulação em um passo com qualquer ciclo a mais. Use uma **ROM de controle**
  (mesmos ganchos, só a instrução original) e compare: se o controle também
  diverge, é tempo. Critério automático: a primeira diferença contínua nasce
  num quadro em que só uma das ROMs atrasou (bit de "quadro concluído").
- **Savestate não atravessa ROMs** (o núcleo travou). Para partir do mesmo
  ponto em ROMs diferentes, copie a RAM (`md.write`) e deixe a pilha.
- **Trapaça de RAM no lugar de jogar**: vitória forçada pelo mesmo caminho do
  jogo (objetivos cumpridos + estado de encerramento), game over idem, senha
  digitada pela interface, teletransporte para as bordas do mapa. Cobre
  transições que um robô não alcançaria jogando.
- **Bateria que funcionou** (`projetos/urban-strike/testes/`): funcional 1P/2P,
  1P x original em todas as fases, transições, bordas, resistência longa com
  sentinelas e cadeia de sprites, caos desde o boot (metade das sementes já
  dentro do modo testado, senão o caos nunca chega lá). Use como modelo.
- **Detector de travamento olha o laço principal, não só o VBlank.** A CPU pode
  sair dos trilhos com a interrupção ainda contando quadros. Use algo que só o
  laço principal atualiza (no Urban Strike, `v_miraQuadro` em voo).
- **Crash que não se reproduz: ponha uma tela de diagnóstico.** Jogos com
  vetores de exceção vazios ($FFFFFFFF) param sem rastro; stubs nos vetores
  livres mostrando vetor, PC, registradores e pilha transformam o relato do
  jogador numa foto com a instrução culpada. Preserve vetores com código e a
  compensação de soma.
- **mdtrace**: dois eventos do mesmo botão no `--input` apagavam um ao outro
  (corrigido). Desconfie da ferramenta quando um caminho óbvio não acontece.

- **"Parada" igual em todas as velocidades pode ser travamento, não espera.** No Landstalker, 496 quadros sem volta do laço
  pareciam uma cena; era uma exceção que o jogo só grava na RAM. Todo medidor confere a exceção antes de classificar.
- **Disassembly que remonta byte a byte não garante a variante expandida.** A de 4 MB do Landstalker tinha a SRAM protegida
  contra escrita e tabelas em endereço ímpar. Prove save e troca de sala antes de construir em cima.

## Processo com quem pede o mod

- Ele decide por rodadas de perguntas até dizer "comece"; a especificação
  fechada vira resumo para confirmar antes de codar.
- Antes de afirmar algo sobre o jogo para ele (estrutura de fases, o que é
  "missão"), confira nos dados: ele conhece o jogo como jogador, e a estrutura
  interna pode diferir (os trechos a pé são "campanhas" internas, para ele são
  parte da missão).
- Trabalho autônomo enquanto ele está fora: testes por RAM e números, sem gerar
  imagem ou vídeo.

## Widescreen (núcleo Genesis Plus GX Wide)

- O núcleo só mostra o que já está no plano e na tabela de sprites. Primeiro ache a
  janela de terreno que o jogo mantém (origem + 512 px) e centre a câmera nela; no Urban
  Strike bastou deslocar os limites.
- A camada de janela (regs. 17/18) é desenhada diferente: use reg. 17 = 0 e janela
  horizontal. Ela começa 8 px antes dos 320.
- Telas fixas: meça as laterais (40 px) por cor em vez de olhar tela por tela; sobram
  poucas (gráfico pré-carregado fora da tela, cor de fundo que não é preta).
- Teste de regressão "igual ao original" precisa de uma montagem sem o widescreen.

## Save no meio da fase (SRAM)

- **Restaurar a RAM inteira funciona** se o jogo já está na mesma fase e no mesmo ponto
  do laço principal, e se há uma rotina que redesenha tudo: a volta da pausa. Prove antes
  de escrever assembly: `md.write` da RAM noutro processo, pausa, e compare tela e RAM.
- **ROM acima de 2 MiB:** SRAM em `$300000`, não em `$200000`. Teste com uma ROM mínima
  nos dois núcleos.
- `md.load_sram(dados)` (antes do 1º `run`) simula ligar o console com um save;
  `md.sram()` devolve só até o último byte diferente de $FF.
- **Variável nova na RAM do mod quebra as sentinelas** dos testes: elas começam em
  `v_fimSave`, o fim da área usada.
- **Script que edita arquivo: calcule o texto antes de abrir para gravar.**
  `open(p, "w").write(f(...))` zera o arquivo se `f` falhar; aconteceu com o `NOTAS.md`,
  que não está no git.

## Redesenhar tela do jogo pode vazar VRAM

A rotina de imagem do Urban Strike reserva tiles a cada chamada. O mod a chamava uma
segunda vez e o menu só soltava uma: a tela seguinte ficava sem espaço e o jogo, preto.
Ao chamar rotina gráfica do jogo, comparar o contador de tiles livres antes e depois.
O teste de caos passava com "0 amostras em voo": zero amostra é falha, não aprovação.

## Mudar o equilíbrio do jogo expõe defeitos dele

Dobrar a cadência de tiro fez aparecer um travamento que já existia no Urban Strike
(pausar na explosão do helicóptero). Depois de mudar cadência, velocidade ou número de
objetos, rodar várias sementes longas ao acaso, não só as que os testes já usavam: a
falha "não achei carga" do teste do guincho parecia só azar, e foi ao procurar outra
semente que o travamento apareceu.

## Teletransporte em teste: esperar a câmera parar

No Urban Strike a câmera leva até ~20 s para assentar depois de mudar a posição do helicóptero, e no caminho carrega e
descarrega áreas. Memória, objetos e atraso medidos antes disso são de outro lugar. E "o contador do VBlank parou" também
acontece em carregamento: deixar rodar mais 300 quadros antes de chamar de travamento.
Parada não basta: com o helicóptero ainda no convés da fragata (estado 6) a câmera fica alguns segundos presa num canto
do mapa antes de vir. Espere ela parar **e** estar perto do alvo (05/12/2026).

## Mais inimigos: carregar só o que está perto da tela

Cabe pouco a mais se tudo fica na memória num raio grande. Procurar como o jogo já tira e devolve objetos (aqui, ao
trocar de pedaço do mapa) e usar o mesmo num raio menor rendeu mais que cortar inimigos. Efeito colateral: o heap fica
cheio de lixo e o save comprimido cresce; zerar a memória livre antes de comprimir. Orçamento por medição, não por conta.

## Teste que procura um estado jogando ao acaso quebra a cada mudança

O `teste_guincho` achava uma carga com sementes fixas; a mira do P2 mudou de limite,
as partidas tomaram outro rumo e ele falhou sem haver defeito. Use o acaso uma vez
para descobrir **onde** o estado acontece e, no teste, leve o jogo direto até lá
pela RAM (de vários minutos para 1 s).

## Defeito que só acontece com o jogador: capturar a RAM do emulador dele

Com o jogo aberto (mesmo pausado), dá para ler a memória do núcleo no processo do RetroArch, achar a RAM do 68000 e gravá-la
na bancada (`md.write`, até a RAM do mod) na mesma fase. O mapa corrompido do NEW+, que horas de tentativa não reproduziam,
apareceu em segundos; depois foi só tirar um item por vez das listas do jogo até o defeito sumir.

Ao copiar um registro do jogo para outro lugar da ROM, ver se algum código lê **antes** dele (deslocamento negativo).

## Contador de vblank não mede lentidão (Urban Strike, 05/12/2026)

Para medir lentidão, use um contador do laço principal do jogo, não o de vblank: o de vblank
sobe 60 por segundo mesmo com o jogo a 30. Ache-o comparando dois trechos da RAM a 60 quadros
de distância, parado e em combate: o do laço sobe 60 quando o jogo está leve e menos quando pesa.
E estado forçado na RAM logo na entrada de uma fase (fim de missão, por exemplo) pode ser desfeito
pela inicialização: espere a fase começar antes de escrever.

## mdtest: opção de núcleo que não foi pedida (05/12/2026)

O Genesis Plus GX Wide lê `value` da variável mesmo quando o frontend responde False. O `mdtest`
deixava o valor da pergunta anterior: com `overclock = 400`, a opção seguinte (colunas extras)
também virava 400 e a tela saía com 1472 px. Corrigido (`value = None` quando a opção não
existe). Toda opção de núcleo passada ao `MD` antes disso pode ter vazado para outras.

Teste com quadro fixo ("no quadro 1560 o N ainda não apareceu") quebra com overclock: o jogo
faz mais por quadro. Espere o estado do jogo (contador de passo, flag), não o número do quadro.

Mapa de altura não é o desenho: na Baja o "chão" (altura 0) inclui a parede e as pernas das
plataformas, e inimigo sorteado ali aparece na água ou na lateral. Para pôr gente "em cima" de
alguma coisa, tire a máscara da própria tela (cor do piso, mundo = tela + câmera) e confira por
teste. Ao teleportar o helicóptero para fotografar, a câmera passa do ponto e volta: espere ela
ficar parada (vários quadros com o mesmo valor) antes do print; ver `gerar_conves.py`.

## Overclock do núcleo só pega depois de ~100 quadros (Zero Tolerance, 11/12/2026)

O Genesis Plus GX atrasa o overclock depois do boot e do `load_state`: a 400% os primeiros ~80
quadros depois de carregar um estado saíram idênticos aos de 100%. Medição de velocidade com
`opcoes={"..._overclock": ...}` só vale depois de rodar uns 150-300 quadros.

## Estado do mdtest no MAME: copiar a RAM inteira (Zero Tolerance, 11/12/2026)

Quando o `mdtrace` não chega a uma situação (o inimigo não nascia pelo caminho de entrada do
MAME, nem com teletransporte), copie a RAM do estado do mdtest para o MAME: `--escreve` com
todas as palavras de $FF0000 até abaixo da pilha, num quadro em que o jogo já está na mesma fase,
chamando `mdtrace.main([...])` do Python (a linha de comando do Windows não comporta 28 mil
escritas). Daí `--watch` e `--trace` mostram o código. Para saber qual chamada do laço faz o
quê sem PC no mdtest: ROM de teste com uma máscara na RAM que pula cada `jsr` escolhido.

## Desvio de teste que lê a RAM: a RAM não começa em zero (05/12/2026)

Um `ifdef NP_TESTE` que trocava o efeito por um endereço lido de `$FFFF18` "se não fosse zero" derrubou o jogo com erro de
endereço no primeiro uso: ali o jogo deixa `$FFFFFFFF`. No teste parecia que o laço tinha travado. Antes de chamar de
travamento, leia o vetor e o quadro de exceção (`$FFFF00` e a pilha salva em `$FF0000+60` pelo `Diag`): o PC e o endereço
acessado apontam a instrução na hora. Desvio de teste só com valor que o próprio teste grava, e tirado depois.

## Sprite ou efeito de outra fase: os tiles dele não estão carregados (05/12/2026)

No Urban Strike cada fase carrega na VRAM só os sprites dela. Escolhi como "poeira" um efeito que, testado na Hawaii,
parecia uma coluna bege; era a animação de morte do soldado a pé da Main Rig, e na Baja apareceu como soldado gigante
morrendo. Antes de usar um objeto ou efeito do jogo, ache onde o próprio jogo o usa (referências ao endereço) e confira que
é da mesma fase; e teste o visual **na fase em que o jogador vai vê-lo**, com uma imagem grande o bastante para reconhecer.
Pelo mesmo motivo, posição de objeto do jogo "ao lado do prédio" se mede na tela: o retângulo guardado no registro não é
o desenho.

## Foto da tela larga: somar os 40 px da esquerda (05/12/2026)

No núcleo wide a tela tem 400 px e começa 40 px antes da câmera: tela X = mundo X − v_camX + 40. Marcar retângulos ou
posições numa foto sem esses 40 leva a conclusões erradas sobre onde as coisas estão desenhadas (no Urban Strike, a
ruína parecia estar na metade direita do prédio, e os soldados de reforço foram para fora da cratera). Antes de tirar
conclusão de uma foto marcada, conferir a marca num objeto conhecido (o próprio helicóptero).

## Cópia de valor do jogo: mudar todas, não só a que se vê (05/12/2026)

O jogo pode guardar o mesmo número em dois lugares e usar cada um para uma coisa. No Urban Strike a vida do objeto
(`$2C`) aceita ou recusa o tiro, mas a morte se decide pela vida do slot (`$C`). O mod baixava só a do objeto: depois
de metade do dano o objeto ficava em 0, recusava os tiros, e o helicóptero não morria nunca. Ao mudar um valor do jogo,
procurar quem mais o lê (watch de leitura no `mdtrace`, ou a rotina inteira até a morte) e testar o efeito final
(o inimigo morre), não só o número escrito.

## Custo antes de implementar: perfilador e simulação (11/12/2026)

Para saber quanto uma rotina pesa sem debugger: gancho em volta do `jsr` que lê o HV counter
(`$C00008`, byte alto = linha) e o contador de VBlank do jogo, e soma as linhas numa variável
de RAM; o `mdtest` lê a soma. Linhas desde o VBlank: `v - $E0` se `v >= $E0`, senão `v + 38`
(NTSC). Cuidado: o tempo medido inclui esperas do próprio jogo (no Zero Tolerance o desenhista
espera o DMA), então compare a 100%, onde a CPU é o gargalo.
Para prever o custo de uma mudança grande (vista 3D mais larga), simule antes: queime CPU na
proporção do trabalho extra (`subq.l`/`bpl.s` = 18 ciclos por volta; o overclock acelera a
queima igual ao jogo) e alongue o DMA ao tamanho novo (destino sobrando estraga a VRAM, mas o
tempo sai certo). Mediu em meia hora o que a implementação levaria dias para mostrar.
Em H40 cabem ~7,6 KB de DMA por VBlank; passar disso custa um VBlank inteiro por quadro.

## Alargar um raycaster e dar ritmo fixo ao jogador (Zero Tolerance, 11/12/2026)

- **Defeito só na tela, RAM certa: olhe o DMA.** Uma faixa vazia na vista larga tinha o
  framebuffer certo na RAM; o sinal "quadro largo" era apagado pela parte 2 do DMA de um quadro
  antes da parte 1 do seguinte. Sinal que vale para um DMA em várias partes: copiar na primeira
  parte e as outras lerem a cópia.
- **Ache todos os pontos de uma constante de tela pelo padrão de código**, não só por
  referência a RAM: projeção = `divs` seguido de `addi.w #$40` (meia largura); desenhista de
  sprite = `lea` da base do framebuffer menos 4; leitores do centro do z-buffer = endereço do
  meio da tabela. Um grep na disassembly linear da ROM inteira acha todos de uma vez; a
  cobertura diz quais rodam.
- **Comando de VDP constante se acha por grep**: escrita em VRAM endereço A = `$4000_0000 |
  (A&$3FFF)<<16 | A>>14`; um intervalo do plano vira um padrão como `#$4[2-7]xx0003`.
- **Regravar o mapa de tiles a cada quadro custa caro**; uma ou duas sentinelas lidas da VRAM
  dizem se o jogo redesenhou o painel e só então regravar.
- **Rodar a lógica do jogador N vezes por quadro**: nos passos extras, "botão do quadro
  anterior" = "botão de agora" (senão um toque vale N vezes); em quadro sem passo, guardar os
  botões novos para o próximo passo. Na demo gravada, 1 passo por quadro. Deixar uma variável
  de RAM que força 1 passo por quadro para os testes que comparam com a ROM original passo a
  passo.
- **Entrar no jogo nos testes por estado (vida cheia, jogador criado)**, não pela taxa de um
  contador de animação: qualquer mudança de velocidade do mod quebra o segundo jeito.
- **Gancho nunca cobre um desvio condicional com `hook` (jsr).** O `jsr` no lugar de
  `cmpi` + `blt` apaga o `blt`: o que vinha depois (um `rts`) passa a rodar sempre, e o
  desenhista de sprites inteiro sumiu sem nenhum teste notar. Se o trecho coberto tem `bcc`,
  use `hookjmp` e refaça o desvio no destino; confira também a instrução logo depois do trecho
  (o `sub` que só rodava no caminho do desvio). E todo efeito visível precisa de um contador
  ou de uma checagem no teste: "o código roda" não aparece em RAM nenhuma por si.
- **Morte para a lógica de propósito**: teste de "não travou" só conta parada com vida > 0.

## Tela com mais sprites do que o motor do jogo aguenta (The Immortal, 12/12/2026)

O inventário de 10 figuras passava do limite de uma passada da fila de sprites (425 tiles) e do
buffer de sprites (488). Em vez de mexer no motor: pôr as figuras na fila uma linha por vez,
copiar os tiles para VRAM que está livre **naquela tela** (o fundo, porque a limpeza da vista
zera a tabela de tiles e tudo é reenviado ao sair) e guardar as entradas prontas; a cada quadro
o jogo monta só o que muda e as entradas fixas entram encadeadas no fim da tabela (até 80).
Antes, confira quem zera e quem reenvia a VRAM que vai usar emprestada.

Sub-rotina auxiliar nova guarda os registradores que usa: um `InvCalcPag` que usava d1 de
rascunho apagou o slot calculado por quem chamou, e o cursor caía no último item da página.
Teste que lê a tela depois de um passo espera um contador de "tela mandada", não alguns quadros:
a troca de página escurece e redesenha por vários quadros.

## Dica de botão (QTE): validar com um jogador simulado, não com a teoria (The Immortal, 12/12/2026)

Para saber se uma dica dá tempo, meça o prazo de verdade por savestate: a cada aviso, esperar d
quadros sem nada e então apertar; o maior d que ainda funciona é o prazo. Reação humana a um sinal
visual ~15 quadros (250 ms): abaixo de ~20 quadros de prazo, a dica tem de nascer antes (num estado
anterior do inimigo que já decide o golpe), senão é enfeite. No The Immortal o golpe "direto" dava
4-10 quadros a partir do aviso, mas vinha sempre depois da recuperação, com o lado fixo pela pose:
avisar no início da recuperação deu 22-46.

A conta de "ataque seguro" copiada do roteiro de teste do mod base era conservadora (nunca mostrava
"A"); a conta "teórica" somando o armado do inimigo errava 5 de 20 porque o jogo **ignora a estocada
no movimento 5** (`$11D06`) e só a aceita no 9. Só o teste com o jogador que obedece à dica depois de
N quadros (`teste_dicas.py`, 15/20/30 quadros, e com `MD_OC=400`) achou isso. Classifique os casos
em que obedecer não podia dar certo (o personagem estava no meio de um golpe próprio, o golpe dele
já em curso pegou o inimigo) separados das falhas da dica.

Desenhar a dica no plano em vez de sprite evita mexer na fila de sprites que o jogo refaz a cada
passo; escreva só quando a dica ou a fase do pisca mudar, com interrupções desligadas. Tiles fixos
cabem nas linhas do nametable que nunca aparecem (plano 128×32: linhas 29-31 com vscroll ≤ 7).
Antes de usar uma paleta, confira a CRAM naquela tela: a do inimigo muda por luta, a da moldura não.

## Mod por cima de outro mod: conferir as melhorias dele com os testes dele (The Immortal, 12/12/2026)

Quando a base é a ROM de outro mod, "implementar as melhorias dele" vira **conferir que o nosso
patch não as quebrou**. O caminho mais curto foi portar os testes do autor para a nossa ponte, não
escrever do zero: trocar a classe de jogo dele (`play.Game`) pela nossa **antes** de importar o
teste (`play.Game = Jogo`) deixou o `retry_test.py` dele rodar sem mudar uma linha. Compare sempre
três ROMs no mesmo caso: a nossa, a base (deve dar igual) e a original (deve dar diferente onde a
melhoria age). Falha que acontece igual na base é do teste, não regressão.

- Um caso por processo quando o caso precisa de SRAM própria (o núcleo só carrega a SRAM antes do
  primeiro quadro); em paralelo, ~40 casos em ~20 s.
- O sinal de "ocupado" do harness dele (`busy()`: prazo do laço atrasado) não pega esperas que
  renovam o prazo (digitação, a espera nova da morte). Procure um contador do que se quer medir:
  rodar a mensagem por savestate e buscar na RAM o byte que muda uma vez por letra.
- Flags de um quadro só (`FF1073` no The Immortal ficou 3 quadros) somem entre dois `until`:
  espere o efeito (flag de Game Over apagada, laço andando), não a flag.
- Medida de tempo só a 100% de CPU: com overclock a própria base falha (a original luta 3x mais
  rápido). Crash e lentidão com overclock ficam no teste de velocidade.
- Evento que depende da sorte (a sombra que ataca em metade das vezes): savestate na entrada da
  sala e esperar N, N+3... passos até acontecer, com N diferente em cada processo.

## Widescreen sem moldura nas laterais: conferir a borda dos sprites (The Immortal, 13/12/2026)

Enquanto a moldura (plano B, prioridade alta) cobria as bordas, ela escondia o que o jogo faz com
sprites além da vista. Com a vista na tela inteira (400 px), duas coisas podem aparecer: o X de
sprite tem só 9 bits (no núcleo Wide, x na tela = X - 88), então um objeto uns 80 px além de uma
borda dá a volta e surge na outra; e um sprite com X = 0 esconde os sprites seguintes da linha.
Não precisa de engenharia reversa da rotina de sprites para saber: leia a lista de sprites que o
jogo monta na RAM (no The Immortal, `FF8D54`) a cada quadro de todas as fases e confira o menor e
o maior X. Lá deu 94-500, porque o jogo só lista objetos perto da vista; a conferência ficou no
teste de widescreen, para pegar uma regressão.

O scroll fino do plano também aparece: com hscroll de 1-8 px, a coluna seguinte do plano entra
na borda; mande uma coluna a mais do que a tela mostra. E posições fixas desenhadas em cima da
vista (dicas, barras) devem sair de uma fórmula da largura, não de números soltos, para mudar a
largura não deixar uma encostada na outra.

## QTE de um toque: juntar toques no vblank e forçar o controle só na lógica (The Immortal, 13/12/2026)

Queixa de quem jogou: a dica de esquiva ficava muito tempo na tela e mesmo assim ele errava a hora,
e a do ataque sumia rápido demais. As duas vinham da mesma conta: a dica acendia assim que o
golpe era previsível (até 0,8 s antes) e o ataque só aparecia enquanto ainda dava tempo de reagir,
o que nos inimigos normais durava ~9 quadros. A saída foi QTE de jogo moderno: a dica acende só na
janela em que um toque funciona, e o toque basta (o mod segura a esquiva ou guarda o ataque).

- **Toque mais curto que o passo da lógica:** o jogo lê o controle uma vez por passo (6 quadros),
  então um toque de 2-4 quadros some. Junte os toques **no vblank**, depois do jogo ler o controle
  (no The Immortal, gancho em `$14DAA`): o que desceu (`novo = pad & ~anterior`) e as combinações
  vistas, com OR, zerados a cada passo.
- **Controle forçado:** troque a rotina que todo mundo usa para ler o controle (`$14E06`) por uma
  que devolve o valor forçado só enquanto uma variável estiver ligada, e ligue a variável só em
  volta da chamada da lógica da luta. Menus, inventário e o vblank continuam vendo o controle de verdade.
- **Botão de borda (A apertado agora):** o jogo guarda um "já estava apertado" que só zera quando
  lê o botão solto. Ao soltar a estocada guardada, force só aquele botão (sem direção, que mudaria
  o golpe) e confira que nos passos antes o forçado não tinha A.
- **Soltar a trava:** não solte no mesmo passo em que aceitou o toque (o inimigo pode ter acabado
  de passar do golpe para a recuperação); solte quando o golpe sai (5→6), quando o inimigo é
  interrompido ou golpeia do outro lado, e por tempo, por segurança.
- **"Ok" fixo e a dica seguinte:** qualquer dica nova tem de poder apagar o "ok". Primeiro o ok
  comia a janela do contra-ataque; depois, nos inimigos mais rápidos, escondia a esquiva do golpe
  direto que vem logo depois da recuperação (dica nascia 11 quadros antes do golpe, golpe levado,
  mago cambaleando, segundo golpe levado). Só apareceu forçando lutas com a lentidão mínima.
- **Golpe que puxa golpe:** depois de levar um golpe o personagem fica alguns passos sem poder
  agir; se a dica espera ele ficar livre, ela nasce tarde e o golpe seguinte também entra. Mostre a
  dica (e aceite o toque) já durante o cambaleio. E quando os golpes vêm colados, alternando de
  lado, deixe tocar o seguinte durante o atual (fila).
- **Lutas forçadas por RAM, com dificuldade gravada:** a rota só passa por algumas salas; os
  defeitos de tempo apareceram ao forçar cada tipo de inimigo com a lentidão mínima e reação de
  20-25 quadros (333-417 ms), não com a reação de 15 que a rota usava.
- **Teste:** o jogador simulado por dica (savestate a cada dica nova, na rota) mede a dica isolada,
  mas a rota ataca sozinha e quase nunca deixa o "A" aparecer. Acrescente um jogador que **só**
  obedece às dicas da primeira à última, a luta inteira, e conte lutas vencidas, golpes dados e
  levados e a folga de cada dica ao acender. Na rota, a passada por dica viu 16 "A" na v0.7; o
  jogador só de dicas viu 165 na v0.8, vencendo as 18 lutas.

## Controle invertido do The Immortal (v0.9): traduzir as rotas, medir a sorte da rota

- **Mudou o controle, traduza a entrada dos testes antigos em vez de reescrevê-los.** As rotas do
  mod base lutam com o controle original; um tradutor no `step` da ponte (`immortal_md.traduz_luta`),
  ligado só quando a ROM tem uma marca na RAM (`V_DINV` = 'DI') e a luta está de pé, fez todas as
  rotas passarem sem tocar nelas. Os jogadores novos passam `cru=True`.
- **Antes de chamar de regressão uma morte do teste de rota, empurre o tempo da base.** No
  `teste_retry` a v0.9 "regrediu" 3 entradas da fase 5; a base morria nas mesmas entradas com 20-60
  quadros de espera depois de cada luta. Lutas que acabam em outro quadro mudam veneno e criaturas.
  Instrumentar vida por quadro (quem tira e quando) separa isso de defeito em minutos.
- **Dica que só dá para ver por uma fração de segundo vira ação automática.** O "A" da estocada
  cabia em poucas aberturas e acendia por ~0,3 s; virou estocada automática nas mesmas aberturas.
- **Critério "igual à base ±5%" reprova melhoria.** Use desigualdade no sentido que importa (não
  mais lento), não distância.

## Vidas infinitas (The Immortal v0.11): ache o desconto, não o teste

- **Para vida/continue infinito, tire a instrução que desconta, não o teste que lê o contador.**
  No The Immortal o `subi.b #1` em `$81E8` virou `nop`: o contador fica no valor inicial e todo
  o resto (Game Over pelo contador, "Try again" que o repõe) segue funcionando sem mudança.
- **Veja se o caminho da morte também serve para outra coisa antes de mudar.** A fase 8 pula as
  tentativas porque o fim do jogo passa pelo mesmo código de morte; mexer ali quebraria o final.
- **Teste que compara com a base campo a campo quebra quando a mudança é de propósito.** Tire o
  campo mudado da comparação e confira o valor novo à parte, em vez de apagar a conferência.
- **Para saber se uma falha antiga é sua, rode a versão anterior junto** (cópia da versão de teste):
  mesmos quadros nas mesmas falhas = não foi a mudança.


## Bugs relatados de memória (The Immortal v0.12)

- **Relato de jogador é pista, não endereço.** "Usei a note e deu Game Over" era o amuleto: a
  rota mostrou que a note só mostra texto. O caminho certo foi achar quem liga o Game Over
  (`move.b #1,($D72,a4)` em `$1261E`), procurar os `jsr` para ele (`4EAE A61E`, a6 = `$18000`)
  e ler a pergunta de cada chamador pela tabela de mensagens (`$1684`/`$177E`). Só dois:
  a morte sem tentativas e "Read the runes here?" SIM. Vida infinita que esquece um Game Over
  direto parece bug para quem joga.
- **Dica que acende para um evento que outra automação vai cancelar é dica falsa.** A seta do
  golpe seguinte era mostrada sem saber que o contra-ataque automático ia interromper esse
  golpe. Teste por savestate: em cada dica, um ramo sem apertar nada; a dica é verdadeira se
  esse ramo leva o golpe. 31 falsas em 492 na v0.11, 0 depois de reaproveitar a mesma conta do
  contra-ataque (`ContraCalc`) na decisão da dica.
- **Texto que espera botão: o critério de "diálogo" não é o modo de digitação.** No The Immortal
  `$948` (texto letra a letra) é 0 em falas importantes; o que separa diálogo de tela de sistema
  é o endereço do texto (`FF0600`): falas da luta, certificado, título e "Prepare" ficam juntos
  no fim da tabela. Contar páginas pelo contador de linha engana: '[' zera o contador antes de
  esperar; a página nova é a 1ª letra depois de zerar.
- **Toque que corta a fila de pausas do fim da página tem de valer como o toque da página**, senão
  o jogador aperta duas vezes. Marcar só quando o toque veio durante a pausa (o "skip" do mod base
  também acende com toque na digitação, e aí a página ainda tem de esperar).
- **Ao fazer o jogo esperar o jogador, as rotas de teste que "esperam passar" travam.** Na ponte,
  `end_of_level`/`end_of_game` tocam A quando um diálogo fica parado 30 quadros, só nas ROMs com a
  espera (marca nos bytes do hook). Nas outras nada muda, e o teste da base segue comparável.
- **Falha antiga atribuída a tempo: prove com duas perturbações na base.** Morte deslocada ±20-60
  quadros e espera de 20-60 quadros depois das lutas; se a base cai com alguma, a entrada é sorte
  da rota. O `teste_retry` faz isso sozinho para cada falha suspeita.
- **Correção visual de outro mod que RAM não mostra: confira no código.** As telas da mod e da base
  andam com tempos de desenho diferentes e a comparação de pixels vira ruído. Bytes iguais no bloco
  dele e nas tabelas, e só geometria (com a origem em múltiplos de 8) na rotina compartilhada, é
  prova mais firme que foto.

## Antes de mapear um jogo, procure a disassembly pública (X-Men 2, 14/12/2026)

- O X-Men 2 tinha uma disassembly completa (MIT) com todas as funções nomeadas e o mapa de RAM, e um
  port de PC que documentou widescreen e 2P a 60. Importar os nomes no Ghidra (`funcao ADDR Nome` em
  lote) e somar as entradas de função à cobertura do `semear` poupou dias. Mesmo assim conferir cada
  endereço no `mdtest` antes de pôr no NOTAS.
- **Jogo compilado com A5 fixo** (MPW C): globais são `-d(a5)`, e ponteiros guardados têm sinal
  (`$FFFFEAA8`). Passar `$00FFEAA8` a uma rotina do jogo que compara ponteiros fez o P1 virar P2.
- **RAM "livre" de outro patch não é livre**: `$FFD030`, usada como flag pelo IPS do BillyTime, valia
  $0330 no boot; o gancho que confiava nela trocou de personagem com lixo e travou. Gancho de
  experimento só com marca mágica gravada pelo teste.
- **Contador de quadro da fase sobrevive à troca de cena**: logo depois de mudar a cena ele ainda tem o
  valor da fase anterior. Esperar ele zerar e voltar a subir (`xm2.esperar_fase`), senão o teste
  "começa" a fase antes de ela carregar. E o último START da seleção pausava a fase seguinte.

## Glitch só em overclock: corrida entre o laço e a V-int (X-Men 2, 14/12/2026)

Jogo que espera o VBlank lendo o bit VB do status da VDP (`and.w ($C00004),d0` em laço), e não uma flag
que a V-int liga, volta antes de a interrupção ser aceita. Se a V-int manda a tabela de sprites ou a fila
de DMA, o laço já começou a reescrevê-las: sprites cortados por um quadro. A 100% a janela é curta demais
para dar defeito; com CPU Speed alto cabem mais instruções nela (no X-Men 2: 100-300% limpos, 400% metade
das telas, 500% quase todas). Correção: depois do bit, esperar a flag que o trabalho da V-int liga.
Como achar: estado salvo a 100%, a mesma entrada **indexada pela passada da lógica** (não pelo quadro) em
cada CPU Speed, e comparar RAM, tela, VRAM e CRAM passada a passada (`x-men-2/testes/caca_overclock.py`).
RAM igual com VRAM ou tela diferente = escrita na VDP que depende do tempo. Compare de 300% para cima:
a 100-200% um quadro lento já muda a lógica de qualquer jogo.

## Medir ajuste de equilíbrio: a variável que o jogo passa, não o efeito no inimigo (X-Men 2, 14/12/2026)

Para medir "dano por golpe" tentei prender um inimigo na frente do herói escrevendo a posição: o voador volta à
rota dele (a posição vem de uma base + onda), e escrever a caixa de colisão também não fez o golpe do Beast
pegar. O que funcionou: achar onde o jogo guarda a força do golpe atual (no X-Men 2, `obj+$70`, que a rotina
de ataque passa ao `TakeDamage`) e ler isso; o golpe real num inimigo fica como conferência quando der.
Teletransporte de jogador parado no chão é desfeito no quadro seguinte (posição presa ao segmento do chão):
pular antes e escrever no ar. Objetos e coleta só existem perto da câmera: levar a câmera junto.


## Poder que atravessa parede: mapa de blocos não é a colisão (X-Men 2, 14/12/2026)

No X-Men 2 a colisão é por segmentos; o bit "sólido" do bloco do mapa só para projéteis e marca o desenho. Um
"piso" sólido no mapa pode não ter segmento (o herói cai através dele) e vice-versa. Para "ficou preso dentro da
parede" use o que se vê (bloco sólido no meio do corpo, por alguns quadros seguidos) e deixe a colisão com o
jogo, que já tem rede própria (o resolvedor devolve o jogador ao último ponto livre quando não consegue
resolver). Para o teste, ache os lugares pelo mapa (parede de 1 bloco com chão dos dois lados) e meça antes no
original. E leia a tabela inteira de dados do poder: havia 11 registros de raio, não os 10 que a rotina compara.


## Um build para 4:3 e Wide: detectar o núcleo pela colisão de sprites (X-Men 2, 14/12/2026)

Dá para a ROM saber se roda no Genesis Plus GX Wide: dois sprites sobrepostos em X de hardware 460 (fora
dos 320, dentro dos 400) só são desenhados no Wide, e a VDP só liga o bit 5 (colisão) do status quando
desenha. Faça uma sonda de controle em X 40 (fora das duas telas): o MAME conta colisão fora da tela, e sem
ela ele "vira" Wide. Rode no boot, com a tela ligada e interrupções desligadas, por 3 quadros. Com a margem
M numa variável de RAM, todo `cmpi #K` de largura vira `cmp (VAR).w` (mesmo tamanho) e M = 0 devolve o
original. O mesmo truque mede o núcleo: o Wide desenha 25 sprites por linha (o bit 6, excesso, liga com 26;
no normal com 21).
Teste de fase com X-Men sorteado não serve depois de mexer no boot: a sonda muda a ordem do sorteio e
outro herói pode não subir onde o anterior subia. Fixe o personagem no teste antes de culpar o patch.


## Física nova em jogo compilado: um gancho antes do estado (X-Men 2, 14/12/2026)

Para mexer no movimento do herói (coyote, buffer, dash, cancelar ataque) bastou um gancho na rotina de cada quadro
do jogador, logo antes de ela chamar o estado atual: ali dá para ler o controle, trocar o estado (`+$5C`) e zerar a
espera dele, e o estado do jogo roda no mesmo quadro. Antes de escrever, separe os quatro jeitos de o jogo ler o
controle: **segurado, apertado agora, solto agora e "latch"** (apertado e ainda seguro, limpo por quem usa). O pulo
lia o latch; a saída da aterrissagem forte lia o apertado. Ligar o bit no lugar errado não faz nada.
Use mecanismos do próprio jogo sempre que existirem: a invencibilidade do dash é o contador de invencibilidade pós-dano
(sem o bit de piscar), o pulo do coyote é a rotina de pulo da classe. E meça antes de "acrescentar": o pulo variável já
existia (gravidade maior com o botão solto), só fraco em um personagem.
Em 2P com passo duplo o controle é lido uma vez a cada 2 VBlanks: teste com apertos de 3 quadros, senão o aperto some.


## Tirar o "recarrega a fase" da morte mexe em tudo que contava com ele (X-Men 2, 15/12/2026)

Se no jogo original a morte do último recarrega a fase, muita coisa fica suja ao morrer porque o carregamento
limpa: câmera desligada, timer preso, jogador ainda ligado ao elevador, chefe que encerra a cena, portão que conta
morto como "já passou". Com um mod que revive no lugar, procure quem lê "não há ninguém vivo" e teste a morte em
cada fase e em cada arena, não só numa. Teste ao acaso (botões sorteados, mortes forçadas, e alarme para câmera
parada, jogador fora da vista e laço congelado) achou o que a leitura do código não tinha mostrado.
A suspeita de quem jogou descreve o que ele fez, não a causa: reproduza com e sem a ação antes de corrigir.

## Espera do VBlank em laço custa caro no emulador; STOP resolve, com cuidado (X-Men 2, 15/12/2026)

Com overclock, o emulador interpreta cada volta do laço que espera o VBlank. Trocar a espera por `STOP` cortou 29-44% do
tempo de emulação a 500%, com jogo idêntico. Cuidados:
- O Genesis Plus GX com overclock executa algumas instruções depois do `STOP`. Se uma delas mascarar a V-int, o jogo
  dorme para sempre. A primeira instrução depois do `STOP` deve abrir a máscara.
- Testar a condição com a máscara em 7 e deixar o `STOP` soltá-la: senão a V-int pode passar entre o teste e o sono.
- Só dormir com a V-int ligada na VDP e o gancho certo, e cair na espera antiga no resto.
- Comparar com a mesma fonte montada sem a mudança e com os mesmos endereços (`-D`), fora a pilha.
- Conferir o teste com uma ROM que trava de propósito. Falha que aparece também na ROM antiga pode ser do teste ou defeito
  antigo: medir no jogo original antes de escrever "é assim no original".

## Atalho que escreve numa variável do jogo tem de respeitar os limites que o jogo supõe (X-Men 2, 15/12/2026)

O mod adiantava o ponto de partida do desenho do mapa para perto da rolagem. O jogo original abria uma cena com lixo na
rolagem, sem efeito, porque a rotina limitava o desenho ao mapa. Com o ponto de partida já fora do mapa, esse limite ficou
negativo, o `dbra` deu a volta e a tela parou quase um minuto. Antes de gravar num estado do jogo, veja que faixa a rotina
seguinte supõe e prenda o valor a ela. E meça o original antes de concluir que o valor estranho é do mod: aqui o lixo era dos dois.

## Código novo no meio do laço muda as sobras de registrador (Landstalker, 16/12/2026)

Com o segundo jogador em campo, o teleporte travava: a rotina do efeito fazia `move.w d0,d1` e indexava uma tabela com `d1.l`. O
original funcionava porque o alto de `d1` calhava de ser zero. Gancho no laço principal deve preservar todos os registradores, mesmo
os que o jogo "não usa" depois. Para achar o ponto, pôr `bra *` (`60FE`) num rótulo por vez numa cópia da ROM, carregar o mesmo
savestate e ver quais são alcançados antes da exceção.

## Comparar original e mod quadro a quadro exige domar o sorteio (Landstalker, 16/12/2026)

O sorteio somava um registrador inteiro com sobra do código interrompido pela V-int, e 67 de 162 salas "mudavam" sem defeito nenhum. Anule
essa soma nas duas cópias e regrave a semente a cada quadro. Aí a comparação fica exata e mostra o que é real: aqui, uma câmera
que parava 2 px atrás quando uma cena travava o laço e um canto do mapa que perdia uma faixa.

## Segundo jogador: rotina do primeiro com outro registrador-base, e as globais trocadas (Landstalker, 16/12/2026)

Passar as rotinas do jogador para `a5` e trocar as poucas globais em volta do passo dá física idêntica sem duplicar código. O teste que prova:
os dois no mesmo lugar, com as mesmas entradas, têm de andar colados (397 salas, 85 mil passos, nenhuma diferença).

## RAM "livre" se prova no jogo inteiro, com a introdução e o final (Landstalker, 16/12/2026)

A sentinela passou em 270 salas, e mesmo assim a sala da introdução e a cena depois do chefe final enchiam a faixa com um valor fixo, por um laço que
começa num buffer 4 KB antes. A busca por símbolo não mostra isso. Procure laços de preenchimento e calcule onde cada um termina.

## Leitura própria do controle: feche as interrupções (Landstalker, 16/12/2026)

Se a V-int também lê o controle, ela pode mudar o TH entre a sua escrita e a sua leitura, e botão preso aparece como solto de vez em quando.

## Trocar rotina lenta por rápida: duas ROMs em lockstep, não revisão (Landstalker, 16/12/2026)

Deixe a antiga nos fontes atrás de uma chave, monte as duas ROMs e compare a RAM inteira e a imagem a cada quadro, em centenas de salas. Achou
comando de DMA com as palavras trocadas e registrador estragado que nenhum teste de jogo acusaria. Diferença que some ao mudar a CPU Speed é
defasagem de um quadro, não defeito: repita a sala em outra velocidade antes de investigar. Laço "cada um contra todos" rende mais
desenrolado (um trecho por entidade, entrando no meio conforme a quantidade): de ~75 para ~30 ciclos por par.

## Câmera suave em jogo isométrico: filtre na tela, não no mapa (Landstalker, 16/12/2026)

Suavizar os eixos A e B do mapa e arredondar cada um faz a tela tremer 1 px para o lado ao andar reto. Filtre x e y da tela, com fração, e
só então volte para A e B. Câmera em pixel ímpar quebra código do jogo que supõe posição par (aqui, o redesenho ao voltar do menu).

## MAME com a interface do mdtest: `ferramentas/mdmame.py` (Landstalker, 16/12/2026)

Os scripts de teste rodam nele quase sem mudança (`run`, `r8`, `w16`, `vram`), com dois controles de 6 botões e SRAM pronta; sem savestate. Use para
conferir o que o Genesis Plus GX perdoa: leitura do controle e dados ao VDP fora do VBlank.

## Tolerância de beirada sem aumentar o alcance (Landstalker, 16/12/2026)

Aceitar o pulo alguns quadros depois da borda faz o personagem pousar mais longe, o que abre atalhos no mapa. Comece o pulo atrasado no passo em
que ele já estaria e recupere a altura que falta aos poucos, até juntar-se à curva do pulo dado na borda: o ganho medido foi zero. Arme a janela só
no passo do próprio personagem; assim alçapão, empurrão e plataforma que some ficam de fora sem lista de exceções. Ponha as janelas em bytes na ROM:
zeradas numa cópia, dão a referência para o teste de "igual ao original".

## Revisar texto: ler a caixa da VRAM e comparar com a fonte (Landstalker, 17/12/2026)

Chamar a rotina de texto do jogo com cada mensagem e comparar os pixels da caixa com a fonte desenhada em Python custa 1 minuto para 98
mensagens e prova o que a conta de largura só supõe. Achou dois defeitos que ninguém procurava: a última letra que o texto acelerado não
mostrava quando a mensagem acaba sem prompt, e uma fala da original cortada no meio da palavra por causa do nome de quem fala.
Para sprite, "defeito" só vale com prova em outro quadro do mesmo sprite: de 124 quadros com furo de 1 pixel, só 4 passaram.

# X-Men 2: Clone Wars

## ROM base

- Arquivo No-Intro: `X-Men 2 - Clone Wars (USA, Europe).zip` (de `C:\Roms`, importado para `roms/`)
- CRC32: 710BC628   SHA-1: 61409E6CF6065AB67D8952B891D8EDCF47777193
- Tamanho: 2 MiB ($000000-$1FFFFF), sem SRAM declarada. Região JEU. Serial GM MK-1550 -00.
- Entrada $1F43AE (ICD_BLK4 da Sega), VBlank $1F4860 e HBlank $1F4870 (stubs que chamam os ponteiros em
  `$210/$214/$218`). Checksum do header confere ($A1A3). Pilha inicial $FFC518.
- **Disassembly pública: há, completa e documentada.** `crabsmack/xmen2disasm` (MIT, 2026): remonta o
  cartucho byte a byte, 3621 funções nomeadas e comentadas, mapa de RAM (`src/ram.asm`) e notas
  (`docs/NOTES.md`). O port `crabsmack/xmen2-pc` (MIT; o motor dele é PolyForm Noncommercial) documenta
  widescreen, 2P a 60 fps e o que precisou mudar. Clonados em `ref/` (fora do git). Ver "Material de
  terceiros" no fim.

## Fatos do motor

- Compilado com Apple MPW C 3.3: funções `link a6`, argumentos na pilha, resultado em d0.
- **A5 = $000200 fixo.** Globais são `-d(a5)` = `$FF0200 - d` (`-$3BBC(a5)` = `$FFC644`); `+d(a5)` é a
  tabela de saltos em `$220 + 8i` (`jsr $4ACA(a5)`). No Ghidra, endereço de RAM menos $10200 = deslocamento.
- **Ponteiros de objeto têm sinal**: o jogo compara `$FFFFEAA8`, não `$00FFEAA8` (`lea -$1758(a5)`).
  Passar `pea ($FFEAA8).l` a `Player_SetCharacter` fez o jogo tratar o P1 como P2 (achado no experimento
  de troca; use `pea (-$1758,a5)` ou endereço curto).
- Objetos com vtable no +0 (classe). Classes por "slots" (+$12 Init, +$26 TakeDamage, +$3E Activate,
  +$4A Update, +$52 Kill...). Jogador = XPLAYER ($F0 bytes).
- **Não há tela de título com menu**: ligou, cai na Sibéria jogando com um X-Men sorteado; sem controle a
  fase acaba (~quadro 1380) e vêm logos, título e demonstrações. Qualquer botão assume o controle.
  START, depois da abertura, **pausa** (testes usam B para entrar).
- Planos 64x32 células (512x256 px): A em VRAM $E000, B em $0000, janela $D000, sprites $F000, H-scroll
  $F400 (reg. $9011; `VDP_InitRegs`).

## RAM (68000, $FF0000–$FFFFFF)

Nomes da xmen2disasm; "conferido" = lido no `mdtest` (14/12/2026) com o comportamento esperado.

| Endereço | Tam. | O que é | Como achei |
|---|---|---|---|
| FFEAA8 | $F0 | objeto do jogador 1 (`g_Player1`); vtable +0 = classe do personagem | ram.asm; conferido (vtable muda com o personagem) |
| FFE9B8 | $F0 | objeto do jogador 2 (`g_Player2`); vtable 0 até o P2 entrar | ram.asm; conferido |
| obj+$08 / +$0C | long | x / y no mundo em 24.8 (`>> 8` = pixel) | mdtest: dump do objeto andando à direita (sobe com a câmera) |
| obj+$68 | word | vida: $700 ao nascer, máx. $900; barras do HUD = (v-1)>>8 + 1 | ram.asm; conferido (cai de $700 a $200 levando dano na Sibéria) |
| obj+$9D | byte | 0 = jogador 1, 1 = jogador 2 (de onde lê o controle) | Player_SetCharacter; experimento |
| obj+$9E | word | medidor de carga (2ª barra do HUD), até $20 | XPlayer_UpdateCharge |
| obj+$5C / +$6C | long/word | estado atual / espera até o próximo | NOTES da disasm; dump |
| obj+$90 | long | flags: 4 pulo duplo usado, 8 pulou, $800 medidor cheio ... | NOTES da disasm |
| obj+$8C | long | ponteiro do "registro do personagem" (dano, pulo, gravidade; ver ROM) | NOTES; diffs dos IPS |
| FFC644 | byte | personagem do P1: 0 Beast 1 Cyclops 2 Gambit 3 Nightcrawler 4 Psylocke 5 Wolverine 6 Magneto, $FF fora | ram.asm; conferido. **Escrever só o índice não troca a classe** (teste: continua o mesmo vtable) |
| FFC645 | byte | personagem do P2 | idem |
| FFC958 / FFC956 | word | vidas P1 / P2 (9 no jogo novo; 8 com o primeiro em jogo) | ram.asm; conferido |
| FFC66C / FFC66A | word | vida levada de uma cena à outra (P1 / P2) | Game_SceneLoop |
| FFCC64 | word | **cena atual** (índice em `g_SceneTable`, lista abaixo) | ram.asm; conferido |
| FFCC66 | word | quadros até a cena acabar (0 = não está acabando) | Scene_EndAfter; conferido |
| FFC93E | byte | cena escrita direto: o laço de cenas não soma 1 (a seleção liga) | Game_SceneLoop; teste |
| FFC66E | word | cena a retomar depois da seleção pós-morte | Game_SceneLoop |
| FFCC5E | long | quadro de jogo: +1 por passada (+2 em 2P) | ram.asm; conferido |
| FFC7DC | word | **contador do laço da fase** (+1 por passada de `Level_FrameLoop`; zera ao carregar). Mede lentidão e travamento | ram.asm; conferido: 60/s em 1P, 30/s em 2P |
| FFC7F0 | long | contador de VBlank | conferido |
| FFC7F8 | byte | "VBlank aconteceu": em 2P o laço espera nele (meio ritmo) | NOTES do port |
| FFC920 | byte | jogadores presentes e vivos (recontado a cada passada) | conferido |
| FFC922 | byte | **passo duplo**: 1 com dois vivos; objetos andam 2 passos e o laço espera 2 VBlanks | `Level_FrameLoop` $1FA176; conferido |
| FFC646 | byte | abertura da Sibéria em andamento | ram.asm |
| FFC5A2 | word | flags de progresso ($10 cura, $20 99 vidas, $40/$80 cena ant./próx., $200 invencível... na pausa) | Pause_HandleInput |
| FFCD72 / FFCD70 | word | câmera x / y (canto sup. esq.; centro = +$A0 / +$70) | ram.asm; conferido |
| FFC770/72, FFC76C/6E | word | limites da câmera x min/máx, y min/máx (alvos em FFC768/6A, FFC764/66) | ram.asm; conferido (Sibéria: x 0..8000) |
| FFCC4A | long | objeto CAMERA (rastreio: `Cam_TrackPlayer` $16136E, `Cam_TrackBoth` $16103C) | ram.asm |
| FFC73E / FFC73A / FFC738 | word | scroll do plano A x, plano B x, plano B y | ram.asm |
| FFCC5A/58/5C/56 | word | janela de nascimento (esq. -128, dir. 448, topo -128, base 352, relativa à câmera) | ram.asm; conferido |
| FFCC48/46/44/42 | word | janela de ativação (-90, 410, -40, 304) | conferido |
| FFCC52/50/54/4E | word | janela de "fora da vista" (-256, 576, -256, 480) | ram.asm |
| FFCD5A | long | tabela de ponteiros de objetos (slot 0 = P1, 1 = P2, depois os da fase) | conferido (Sibéria: $FF5012, 22 slots) |
| FFEE0E | word | quantos slots | conferido |
| FFEE0A | long | armazenamento dos objetos da fase ($C2 bytes cada) | conferido ($FF5072) |
| FFC924 / FFC928 | long/word | registros de nascimento (14 bytes) / quantidade | ram.asm |
| FFEE10 | byte | streaming do mapa estreito (1 = margem normal) | ram.asm |
| FFC7CA / FFC7C8 | word | P1 / P2: botões segurados neste quadro (bits 0-3 UDLR, $10 B, $20 C, $40 A, $80 START, $100 Z, $200 Y, $400 X) | ram.asm |
| FFC7DA / FFC7D8 | word | P1 / P2: botões apertados agora | ram.asm |
| FFFA58 / FFFA5A | word | leitura crua do controle no VBlank ($4000 = 6 botões, $8000 = sem controle) | ram.asm |
| FFE226 | $280 | tabela de sprites na RAM, mandada à VRAM $F000 a cada VBlank | ram.asm |
| FFC7C7 | byte | **RAM do mod** (`MOD_SEGURA`): bit 7 = a última passada 2P estourou o quadro; bits 0-6 = passadas que ainda ficam no passo duplo. Byte de alinhamento depois das 7 máscaras de ação (`g_ActionButtonMasks` FFC7C0, índices 0-6): nenhum acesso na disasm; sentinela $5A intacta nas 23 fases 2P, numa morte e em 9000 quadros sem controle | disasm; sentinela (14/12/2026) |
| FFC7F4 | byte | `g_FrameUpdated`: o `VDP_FrameUpdate` (V-int) já fez o trabalho deste quadro; `VDP_WaitVBlank` zera. A correção do passo 1 espera nele | ram.asm; caça de overclock |
| FFC7F6 | byte | `g_VBlankFrameDone`: a fila de DMA foi mandada nesta V-int | ram.asm |
| FFC7EC | long | `g_VBlankHook`: gancho de sistema da V-int; $0000531A (= `$511A(a5)`) é o `VDP_FrameUpdate` | Sys_InitGameVideo; conferido |
| FFE4B6 | byte | `g_DmaFlushReq`: o laço liga no fim da passada (tabela de sprites e fila de DMA prontas); a V-int manda e zera | ram.asm; caça de overclock (diferia na RAM a 100%) |
| FFE4B8 | word | `g_VdpReg1`: cópia do registro 1 da VDP ($40 tela ligada) | ram.asm |
| FFC646 | byte | `g_SiberiaIntro`: **só com ele ligado o P2 entra no meio da fase** (`Player2_StartLife` devolve 0 sem ele); fora da Sibéria o 2P só entra na seleção | Player2_StartLife; teste (START do P2 em SentinelsD1 não faz nada) |
| FFC94E | byte | redesenhar o HUD | ram.asm |
| FFC942 | byte | dentro do laço de uma fase (Player_SetCharacter só inicializa o objeto com isto ligado) | ram.asm |
| FFC6F2 | word | na seleção: quantos rostos (6, ou 7 com Magneto) | PlayerSelect_Run; conferido |
| FFC6D8 / FFC6D4 | long | cursor do P1 / P2 na seleção (+$3C personagem, +$40 confirmou) | conferido |
| FFE7AC / FFE8AE | obj | bomba de fluxo e globo do Magneto (um de cada, reaproveitados) | ram.asm |
| FFE95E | 3x$10 | cartas do Gambit (não são objetos) | NOTES |
| obj+$E0..$EF | — | **RAM do mod, só no objeto do Nightcrawler** (classe $C6 bytes, objeto do jogador $F0): +$E0 vigia ($5A armada; o Cyclops usa +$E0 como "raio ativo" 0/1, por isso o valor mágico), +$E1 quadros preso, +$E2 long / +$E6 / +$E8 / +$EA word = +$94/+$98/+$9A/+$C0 de antes do teleporte, +$EC/+$EE word = x/y de onde teleportou | XClimber/Nightcrawler GetSize; passo 3 |
| FFE95E | 3x$10 | cartas do Gambit: +0 x, +4 y (24.8), +8/+$A vx/vy, +$E tipo ($FF livre) | NOTES; passo 3 (medido) |
| obj+$44 | long | animação atual (script; 0 = nenhuma). Magneto flutuando = `Tbl_MagnetoAnim` (long em `$200+$467A+2`); espera do Gambit = $1CEC6E | Magneto_AirSteer, XPlayer_StateStand |
| obj+$16/+$18, +$1E/+$20 | word | vx/vy e ax/ay (1/256 px por quadro); +$20 é a gravidade no ar | Magneto_HoverDamp |
| obj+$D0, +$D4/+$D6 | long/word | Cyclops: registro do raio no nível (= instância +$14) e origem do raio na tela; +$BC+$1C/+$1E corte x/y da sonda ($FFFF = sem corte); +$E0 raio ativo | Cyclops_StartBeam/DrawBeam; passo 3 |
| FFC76C/6E, FFC770/72 | word | limites da câmera (y mín/máx, x mín/máx): fundo da fase = y máx + 224 | ram.asm; passo 3 |
| FFCC36 | byte | `g_SolidMapIsBg`: as sondas de bloco usam o mapa do plano B (Sibéria) | ram.asm |
| FFC77C/88/8E/92 | — | mapa de blocos do plano A: ponteiro, altura e largura em blocos de 32 px, tabela de linhas (plano B: FFC778/84/8A/86). Bloco: bit $4000 sólido | ram.asm; `xm2.solido` |
| FFD030 | — | **não é livre**: valia $0330 no boot (o BillyTime usa como flag do voo). O experimento travou usando-a | experimento |

### Cenas (`g_SceneTable`, lida no boot)

| Cena | Nome | | Cena | Nome |
|---|---|---|---|---|
| 0 | SiberiaB1 Blizzard | | 24 | CerebroScreen Savage |
| 1 | CerebroScreen Sentinels | | 25 | SavageC1 Jungle_1 |
| 2 | SentinelsD1 Exterior_1 | | 27 | SavageB1 Jungle_2 |
| 4 | SentinelsB1 Exterior_3 | | 29 | SavageA2 Perimeter_1 |
| 6 | SentinelsA1 CoolantCore | | 31 | SavageA3 Perimeter_2 |
| 7 | SentinelsB2 Exterior_Escape | | 33 | SavageA4 Chamber (Tusk) |
| 8 | CerebroScreen Avalon | | 34 | CerebroScreen Space |
| 9 | AvalonB1 Exterior | | 35 | SpaceB1 Maintenance_Shaft |
| 11 | AvalonB2 InnerShell | | 37 | SpaceA1 Space_Elevator |
| 13 | AvalonA2 Falling_Room | | 38 | CerebroScreen Clone |
| 15 | AvalonA3 Exodus | | 39 | CloneA1 Factory_Floor_1 |
| 17 | AvalonA4 Throne_Room (Magneto) | | 41 | CloneA2 Vertical_Corridor_1 |
| 18 | CerebroScreen BaniMaza | | 43 | CloneA5 BroodBoss |
| 19 | BaniMazaB2 Exterior | | 44 | FinalText |
| 21 | BaniMazaA1 Moving_Blocks | | 45 | Credits |
| 23 | BaniMazaA2 ApocalypseBoss | | 46 | Failure (game over) |
| 3,5,10,12,... | CerebroScreen PlayerSelect (entre fases) | | 47 | PlayerSelect (depois de morrer) · 48 LogoAndDemo |

- **Magneto liberado**: `PlayerSelect_Run` usa a tabela de 7 rostos quando CENA >= 18 (Cerebro BaniMaza,
  depois de Avalon); antes, se um jogador era Magneto, sorteia 0-5. Não há flag: é pela cena. Conferido
  (`teste_fases.py`: 6 rostos na 1ª seleção, 7 depois de Avalon).
- **Trocar de fase pela RAM** (conferido nas 23): `CENA = alvo - 1`, `FFC93E = 0`, `CENA_FIM = 1`. A
  cena atual acaba no quadro seguinte, o laço soma 1 e carrega o alvo com o mesmo X-Men e vida restaurada
  ($700 se estava abaixo). `QUADRO_FASE` fica com o valor velho até a fase carregar: espere ele zerar
  (`xm2.esperar_fase`). Não escrever a cena com a fase pausada.
- Vida e vidas são **por jogador**, não por X-Men: morreu, gasta uma vida e vai à seleção (cena 47) com
  $700. Sem vidas: o jogador sai; os dois sem vida: Failure.

## ROM: rotinas e dados

| Endereço | O que é | Observação |
|---|---|---|
| $005466 | `Game_Main` | inicializa e roda `Game_SceneLoop` para sempre |
| $005CC6 | `Game_SceneLoop` | roda as cenas; depois de cada uma: vida -> FFC66C, gasta vida, seleção ou Failure. `$5DDE addq #1,CENA` (gancho do save do BillyTime) |
| $005C7C | `Game_ResetPlayers` | jogo novo: 9 vidas, ninguém em jogo, cena 0 |
| $005FA2 | `Player_SetCharacter(classe, jogador)` | **troca a classe de um jogador vivo no lugar** (Kill + Init na mesma posição, vida $700, Activate). Base do passo 5 |
| $0060B0-$0061B8 | `Player1_Set*` / `Player2_Set*` | atalhos por personagem (sem Magneto) |
| $0061D0 | `Player_CharIndexOf` | classe -> índice 0-6 |
| $006242 | `Player1_StartLife` | vida nova no meio da fase (personagem igual ou sorteado), usado pela entrada do 2P |
| $006386 / $006584 | `HUD_UpdateHealthBars` / `HUD_Redraw` | HUD |
| $006672 | `Player_CalcMaxTiles` | VRAM reservada por jogador = maior conjunto de tiles entre os 7 (troca não estoura VRAM) |
| $0656B0 | `PlayerSelect_Run` | tela de seleção; tabela de 7 rostos se CENA >= 18 |
| $066F44 | `PlayerSelect_RunScene` | seleção depois de morrer |
| $15CAA4 | `Pause_Check` | START: pausa, ou entrada de jogador com vida |
| $15C5D6.. | `Pause_HandleInput` | combinações na pausa (trapaças por flag em FFC5A2) |
| $15D988 | `Obj_AllocPool` | tabela de objetos da fase |
| $15E7FA / $15E55A | `Actor_Update` / `Actor_Draw` | atualização e desenho de objeto (tela x = (x>>8) - câmera) |
| $15F95C / $15DB26 | `Spawn_InitRecords` / `Actor_SpawnRecInView` | nascimento por janela em volta da câmera |
| $16103C / $16136E / $161816 | `Cam_TrackBoth` / `Cam_TrackPlayer` / `Cam_DefaultUpdate` | câmera: 2P mira o meio com zona morta; 1P segue com casos especiais |
| $1F5F78 | `Cam_SetPos` | aplica os limites e recalcula o scroll |
| $1F98A8 | `Level_Load` | carrega fase; põe as janelas de nascimento/ativação (constantes de largura) |
| $200000.. | código do mod (`build/x-men-2-plus.lst`) | `PassoInicio`, `PassoFim`, `NovoWaitVBlank` (passo 1); `DnaCheio`, `CargaPasso`, `AbreParedeClone` (passo 2); `Raio_*`, `SondaRaio`, `MagnetoAr`/`Voar`, `AtravessaNC`, `ArmaNC`, `VigiaNC` (passo 3) |
| $1FA124 | **`Level_FrameLoop`** (laço principal da fase) | entrada, demo, objetos, timers, sprites, DMA. `$1FA176 move.b d3,g_TwoPlayerStep`; `$1FA6C0` espera o VBlank extra em 2P |
| $1FA6FE | `Level_Run` | fade, classes, laço, fim |
| $1FDCCA | `Irq_VBlank` | lê controles, conta, chama ganchos `FFC7EC` (sistema) e `FFC7E8` (jogo) |
| $1FDC90 | `VDP_FrameUpdate` | uma vez por quadro: paleta, scroll, fila de DMA (sprites -> $F000) |
| $1FDC5C | `VDP_WaitVBlank` | espera o VBlank **pelo bit VB do status da VDP, não pela V-int**: corrida com overclock (ver "Overclock") |
| $1FDA56 | `Pad_Update` | bordas dos botões |
| $1F0A94 | `XPlayer_StateControl` | estado central do jogador: A especial, B ataque, C pulo |
| $1F2306 | `XPlayer_Jump` | pulo: vy do registro do personagem (+$10) |
| $1F293A / $1F2AEA | `XPlayer_CanDoubleJump` / `XPlayer_DoubleJump` | pulo duplo |
| $1F2126 | `XPlayer_UpdateCharge` | carga: +1 por passo (2 em 2P) até $20; `$1F2175` = o 1 |
| $1F1DEC | `XPlayer_TakeDamage` | dano no jogador |
| $1F1D88 | `XPlayer_AddHealth` | +N barras, limitado a 1..$900 |
| $1F3C7C | `XPlayer_StateHurt` | estado de dor |
| $197A3C | `Wolverine_Update` | **regeneração**: `$197A64 move.w #$384,$C4(a4)` (900 quadros entre ganhos), `$197A6A cmpi.w #$300,$68(a4)` (só abaixo de 3 barras) |
| $1A757E.. | `Nightcrawler_StartTeleport` e estados ($1A775E `StateTeleport`) | teletransporte: para ao tocar segmento |
| $1CDB32 | `Magneto_AirSteer` | original: A no ar liga/desliga o flutuar; mod v0.15: C apertado no ar e seguro voa |
| $1F8B42 | `Obj_CollideSegs` | colisão com o chão/paredes (gancho do Wall Warp em $1F8BAC) |
| $113D20 | `XNpc_TakeDamage` | dano em inimigo |
| $1177AA.. | `*PowerUp_Collect` | DNA: Segment +1, XPowerPlus +3 (`$1179AD` = 3), MondoPlus = cheia ($117AD6 `move.w #$900,$68(a4)`) |
| $05CF68 | `Tusk_Init` | vida 30 em `$05CFA4` (word $001E); o Tusk está em BaniMazaB2 |
| $0DCF58 | `Blast_StateStick` | `$0DCFA0 move.w #$3C,$6C(a4)`: o que o Ultimate muda para "portas abertas por mais tempo" |
| $182A16 | registro do Beast ($5E bytes) | +0..7 força dos ataques |
| $1B9002 | registro da Psylocke | +4 força da espada; +$E gravidade normal |
| $1CD99C | registro do Magneto | +$E gravidade |
| $1CEE64 | registro do Gambit | +$E gravidade |
| $1E2CFC | `Cyclops_StartBeam` | raio: força 1/2/4 por vida e carga |

Registro do personagem (obj+$8C, $5E bytes, `docs/NOTES.md` da disasm): +0..7 força dos ataques, +$C/+$E
gravidade (pulo solto / normal), +$10 vy do pulo, +$12/+$14 velocidade/aceleração no ar, +$18 queda máx.,
+$1C/+$1E andar, +$22 janela de combo, +$4E/+$50 janela do pulo duplo, +$52 impulso.

## Comportamento medido (14/12/2026, `testes/`)

- **Ritmo**: 1P = 60 passadas de lógica por segundo; **2P = 30 de propósito** (passo duplo, FFC922),
  não por falta de CPU: a 400% continua 30. Lentidão real a 100% em 1P só em CloneA1 (mín. 47/s),
  CloneA2 (41) e AvalonB1 (52); em 2P BaniMazaB2 e CloneA2.
- **Overclock (CPU Speed) 400% e 500%**: o jogo **não acelera** (laço a 60/s em 1P, 30/s em 2P, preso ao
  VBlank), **não trava** em nenhuma das 23 fases (1800 quadros cada, 1P e 2P, roteiro com ataques e
  pulos) nem no ciclo sem controle (Sibéria, logos, título, demos, 6000 quadros); a lentidão de 1P some
  (exceto o vale de CloneA2, que aparece igual a 100/400/500%: é parada do roteiro da fase, não CPU).
  Glitch visual não foi medido (sem imagens); nada em RAM indicou.
- **2P a 60 passadas (experimento)**: `$1FA172 seq d3` -> `moveq #0,d3` (2 bytes) deixa o passo simples
  com dois vivos. A 400% e 500% as 23 fases rodam a 60/s cheios (mín. 59, só o vale do roteiro de
  CloneA2), sem crash; a 100% rodam 37-60/s (lento, permitido). ROM de experimento fora do projeto.
- **Troca de X-Men no meio da fase (experimento)**: gancho em `$1FA16A` chamando
  `Player_SetCharacter(classe, g_Player1)` com a classe da tabela de saltos ($2B9A Beast, $2BA2
  Nightcrawler, $2BAA Psylocke, $2BB2 Wolverine, $2BBA Magneto, $2BC2 Gambit, $2BCA Cyclops; classe =
  long em `$200 + jt + 2`). Os 7 entram na Sibéria no mesmo lugar, carregam os tiles (900-2300 bytes de
  VRAM mudam), andam, pulam, o laço segue. Falta: o índice FFC644 e o HUD não se atualizam sozinhos, e a
  vida volta a $700 (o pool reescreve).

## Overclock e 2P a 60 (passo 1, 14/12/2026)

- **2P a 60 passadas/s, mesmo ritmo de jogo**: ganchos `PassoInicio` ($1FA16A, escolhe o passo) e `PassoFim`
  ($1FA6AE) no `Level_FrameLoop` (constantes `PASSADAS_2P` e `SEGURA_PASSO` no main.asm). Passo 0 com dois
  vivos; **adaptativo**: se `g_FrameTick` (FFC7F8) está ligado no fim da passada, a V-int veio durante o grosso
  dela (o laço o zera antes da entrada e dos objetos): a passada estourou o quadro. **Duas seguidas** estourando
  põem o jogo `SEGURA_PASSO` (90) passadas no passo duplo do original (30 x 2); uma só não (com uma só, um
  carregamento pontual derrubava BaniMazaB2 e CloneA2 a 30 por 4 s a 400%). Sem o adaptativo, a 100% o 2P
  ficava mais lento que o original (Sibéria 2P: 75 passos de jogo em 120 VBlanks). Medido nas 23 fases 2P:
  a 100%, ritmo de jogo médio 56,97/s contra 57,34 do original (quedas curtas a 54 em algumas fases), com o
  laço entre 30 e 60/s (média bem acima dos 30 do original); a 400%, 60 cheios (só o vale de roteiro de CloneA2).
  Leitores de `g_TwoPlayerStep` na disasm: 152 funções; 140 `tst.b` (escolhem 2 ou 1), 7 `move.b` usados como
  `passo+1` (`Cam_TrackPlayer`, `XPlayer_Draw` $1F1A2E, `Nightcrawler_StateTeleportFlash` $1A7848,
  `BioNpc_UpdateStunned` $114C4C, `FluxBomb_Update` $158A60) ou como deslocamento (`XPlayer_AirSteer` $1F241C,
  `Actor_Move` $1F4C56, `SwampFly_StateFly` $0C0A52, onde o `lsr` é código morto), 22 `clr.b` e 5 `move.b #1` em
  carregadores de fase (só valem até a 1ª passada). Com passo 0 **todo leitor toma o caminho do 1P**, e 60 passadas
  de 1P é o ritmo do 1P original (o 2P original fazia 30 x 2). Medido a 400%: quadro de jogo (FFCC5E) 60/s em 1P,
  2P original e 2P mod; andar 165 px/s nos três; medidor de carga do Cyclops enche em 32 VBlanks em 1P e 2P
  (`teste_ritmo_2p.py`). `PlayerSelect_Run` herda o 0 (não espera o 2º VBlank).
- **Glitch de overclock achado e corrigido: corrida do VBlank.** `VDP_WaitVBlank` espera o bit VB do status
  subir e volta; a V-int (que manda a tabela de sprites e a fila de DMA, `VDP_FrameUpdate`) é aceita um pouco
  depois. Nessa janela o laço já começa a passada seguinte (`Spr_BeginFrame` reescreve FFE226) e a V-int manda
  a tabela pela metade (link de sprite cortado: sprites somem/piscam/trocam de pedaço por um quadro). Com mais
  CPU cabem mais instruções na janela. Medido no original, mesma entrada e mesma RAM de lógica: 100, 200 e 300%
  dão telas idênticas; **a 400% metade das telas da Sibéria difere, a 500% quase todas**, no Wide pior (ex.:
  VRAM $F0FB, link do sprite 31: 00 a 200%, $20 a 400%, com a RAM idêntica). Correção: `NovoWaitVBlank`
  (gancho em $1FDC5C): depois do bit VB, se o gancho é o `VDP_FrameUpdate` e a V-int não está mascarada,
  espera `g_FrameUpdated` (ou o VBlank acabar). Depois dela, 200/300/400/500% dão a mesma RAM e a mesma tela
  passada a passada nas 23 fases, 1P e 2P, no núcleo normal (`caca_overclock.py`, 460 execuções de 1500 passadas).
- **Não reproduzido** (registrado como foi procurado): o jogo **não acelera**: laço preso ao VBlank em toda
  fase; nas cenas fora da fase (Sibéria de abertura, logos, título, demos, Cerebro, seleção) a duração em quadros
  é igual a 100/400/500%, só os carregamentos encurtam (`cenas_overclock.py`). Os laços de espera por CPU da
  ROM são só `Z80_DriverPause` (repete até o Z80 responder) e `Z80_ResetRun` (pulso de reset): não marcam
  tempo. Leituras de hardware na lógica: só a HV da VDP no sorteio do X-Men da Sibéria (por isso o X-Men do boot
  muda com o overclock) e o status do Z80 no BroodClaw. **Nenhum travamento ou reinício** em 460 execuções
  (23 fases x 1P/2P x 2 núcleos x 100/200/300/400/500%, combate por roteiro) nem nos ciclos sem controle.
- **Diferenças que sobram, todas pequenas e não de overclock:**
  - Wide: poucos pixels nas faixas laterais (x < 40 ou >= 360), no alto da tela, com RAM/VRAM/CRAM iguais: a
    coluna que o streamer do mapa escreve durante a tela; a 320 px fica fora da vista. Passo 4 (streamer).
  - AvalonA2 2P a 400%: uma cor do HUD em ~60 px de 10 linhas (linhas 15-25) difere por um quadro, com tudo
    igual no fim do quadro: cor trocada no meio da tela numa linha que depende da CPU. Desprezível.
  - 100% e 200%: quando uma passada atrasa (quadro lento), algo preso ao VBlank roda uma vez a mais e a lógica
    diverge (AvalonA4 a 200%: 603 x 602 quadros; câmera do Magneto). Igual no original; lento é permitido a 100%.

## Ajustes do passo 2 (14/12/2026)

Constantes no topo do `main.asm`; teste `testes/teste_ajustes.py` (mede mod e original por RAM, ~12 s) e
`testes/teste_clone.py`. Números medidos (original -> mod):

| Ajuste | Onde | Medido |
|---|---|---|
| Carga de Cyclops e Gambit 2x (`CARGA_CYCLOPS/GAMBIT`) | gancho `CargaPasso` em `XPlayer_UpdateCharge` $1F216A (12 bytes: o "2 em passo duplo, senão 1"); multiplica pelo X-Men do jogador (`FFC644 + obj+$9D`) e limita a $20 | segurando A até $20: 32 -> 16 VBlanks; Nightcrawler (o medidor dá a distância do teleporte) fica 16 |
| Pulo +25% de Psylocke, Gambit, Magneto (`GRAV_*`) | registro +$E (gravidade com C segurado, `XPlayer_Jump` copia para obj+$20): $1B9010, $1CEE72, $1CD9AA | SavageC1 (céu aberto): 116 -> 146, 103 -> 129, 165 -> 206 px; Beast 124 igual. Início de SentinelsD1 tem teto: o pulo para nele igual no original (108/92/101 px; vy zera) e volta ao chão |
| Dano: Psylocke 2 -> 3, Beast 2x (`PSYLOCKE_ESPADA`, `BEAST_DANO`) | registro +0..7 (força por ataque) $1B9002, $182A16. A força do golpe atual fica em **obj+$70** e `XPlayer_Attack` ($1F1FEE) a passa ao `TakeDamage` do alvo | obj+$70 com B, cima+B, baixo+B: Beast 4 -> 8, Psylocke 2 -> 3, Wolverine 2 igual; voador de SentinelsD1 perde 2 -> 3 por golpe de espada |
| Faísca do golpe por faixa | `XPlayer_Attack` $1F2080 (16 bytes): o original só reconhece força 1/2/4/8 e o resto caía na menor | <2, <4, <8, >=8; valores originais iguais |
| Wolverine regenera 4x (`WOLV_REGEN`) | `Wolverine_Update` $197A64 `move.w #$384,$C4(a4)` -> 225; o limite `$197A6A cmpi.w #$300` não muda | de $50: 901 -> 226 VBlanks entre ganhos; para em $300 nos dois |
| DNA grande +4 (`DNA_GRANDE`) | `XPowerPlusPowerUp_Collect` $1179AC `moveq #3,d0` | de $200: $500 -> $600 |
| DNA cheio +1 vida (`DNA_CHEIO_VIDA`, `VIDAS_MAX` 99) | gancho `DnaCheio` em `MondoPlusPowerUp_Collect` $117AD6: vida $900 e vidas de quem pegou (obj+$9D: P1 FFC958, P2 FFC956) | de $200: $900 e vidas +0 -> +1 |
| Tusk metade (`TUSK_VIDA`) | `Tusk_Init` $05CFA2 `move.w #$1E,$68(a4)` | vida ao nascer 30 -> 15. **O Tusk fica em BaniMazaB2** (cena 19), (1712, 320) |
| Porta elétrica (`PORTA_ABERTA`) | `Blast_StateStick` $0DCFA0 `move.w #$3C,$6C(a4)` -> 150 | chave 1 de SentinelsD1: aberta 52 -> 143 de cada 181 quadros; ainda fecha entre os choques |
| Clone de Magneto (`CLONE_PAREDE_LIVRE`) | gancho `AbreParedeClone` em `CloneA5_InitTileHooks` $0883B4: `Seg_FindInBlock($14, $5B, 28)` + `Seg_Free` | ver abaixo |

Como as portas funcionam (SentinelsD1, `g_SentinelsD1Flags` FFC606 = ponteiro para 15 words, uma por chave):
o painel (`CONTROLPANEL`) destruído liga o bit 0 da chave; a caixa (`CONTROLBOX`) da mesma chave passa a
atirar choques (`BLAST`) a cada +$9E quadros ($B4 = 180); o choque que gruda na parede liga o bit 1 por
+$6C quadros; a `SENTINELDOOR` fica aberta (estado $0DE71A, segmento desligado) enquanto o bit 1 está ligado.
Com 255 (o valor do Ultimate) dois choques se sobrepõem e o primeiro a soltar apaga o bit: por isso 150.

Clone de Magneto (CloneA5, cena 43; conferida pelo teste):
- O EVILMAGNETO (classe $099EF6) é um objeto colocado na fase, arena em x 3168, y 928 (trava com os
  jogadores em x 3064..3272). São 7 clones fixos, um por arena, não "o do seu personagem".
- A parede é o **segmento de colisão nº 119** (`g_Segs` FFCE2E + 119 x $14 = FFD77A, tipo $14, flags $A4),
  x 2880-2944, y 824-936; os tiles $4000 do mapa só param projéteis. Corredor antes dela: y 928, x 2752-2855.
- Segredo do original, chave `g_SceneVar3B08` (FFC6F8): matar o clone do seu personagem liga o bit 8+tipo
  (`XClone_TakeDamage`); acertar o gancho de tile 6 (`XClone_TileHookReward`, col 45, linhas 48-50) com esse
  bit liga o bit 1; acertar a parede (gancho 3, `XClone_TileHookOpenWall` $0995xx, col 90-91, linhas 26-28)
  com os dois abre. Jogador Magneto nunca abre.
- `g_CloneMakerKills` FFC5C4: 2 mortes fazem o `EVILMAKER` chamar `XClone_StartMakerMode`, que instala o gancho
  do segmento tipo $19 (FFCDFA = $099C22; tabela de ganchos de segmento em FFCD96, +$64 = tipo $19). O segmento $19 nº 120 (x 2912-2976) é a cerca da arena.
- Teleporte do jogador no chão é desfeito no quadro seguinte (preso ao segmento); no ar pega. O teste escreve
  +8/+$C, +$10/+$12, +$98/+$9A, os pontos seguros FFC01C/FFC018 e FFEE9C/FFEE98 e limpa o bit $200 de +$90.

Achados úteis para os testes (`xm2.py`): `com_xmen(md, c, cena)` escolhe o X-Men (escreve a classe no +0 do
P1 e o índice; a fase nova roda o Init); `objetos(md, classe)`; `teleporte` (pula e põe a câmera junto).
Classes: DNA grande $117DAE, DNA cheio $117EB8, Tusk $05D03A, SentinelDoor $0DE9A0. Lista de classes da fase
em FFC900 (ponteiro para ROM: word bytes, depois descritores); registros de nascimento em FFC924 (14 bytes,
+$A = entrada de 16 bytes: word classe, x, y, parâmetros). Caixa do objeto +$4C..+$52 e +$54..+$5A (`Obj_UpdateBoxes`).
**A coleta de DNA só acontece com vida abaixo de $900** (`PowerUp_Update`).

## Poderes do passo 3 (14/12/2026)

Constantes no topo do `main.asm`; teste `testes/teste_poderes.py` (mede mod e original por RAM, ~11 s).

**Nightcrawler** (teleporte atravessa paredes e pisos; volta sozinho ao chão seguro):
- Teleporte: `Nightcrawler_StartTeleport` $1A757E (A solto; distância = medidor +$9E, mín. $E, viagem de
  10 px por quadro enquanto +$C4 -= 2), `TeleportVanish` $1A76E6 (23 quadros de animação), `StateTeleport`
  $1A775E (para ao tocar segmento, +$7B != $FF, ou a 176 px de altura do ponto seguro), `TeleportDone` $1A77F0.
  Com o medidor cheio anda 160 px.
- Atravessar: gancho `AtravessaNC` em `Obj_CollideSegs` $1F8BAC (o mesmo ponto do Wall Warp do BillyTime):
  objeto com a classe do Nightcrawler no estado `StateTeleport` -> o contato vira 1 (nenhum). Vale para P1 e P2.
- Chão seguro: `XPlayer_Update` grava +$94 (segmento), +$98/+$9A (x, y), +$C0 (modo de escalada) todo quadro
  no chão (`XClimber_SaveSafePos`); `PlaceAtSafePos` (vtable +$9E; `XClimber_PlaceAtSafePos` $1F413E) põe de
  volta sem dano, como o reaparecer do 2P (`XPlayer_StateRejoin` $1F0834). `ArmaNC` (gancho em $1A76F0, começo
  da viagem) copia esses campos para +$E2..+$EB e arma a vigia; `VigiaNC` (gancho em `Nightcrawler_UpdateCharge`
  $1A7A86, slot +$76, chamado todo quadro no fim do `XPlayer_Update`) devolve se o meio do corpo (pé - 24 px)
  está em bloco sólido ou fora do mapa por 8 quadros seguidos (`Tile_TestAt(0, x, y, plano, $4000, 0)`, que
  dá 1 fora do mapa), ou se o pé passou do fundo (y máx. da câmera + 224 + 32). Pousou num lugar livre: desarma.
- **O jogo já tem uma rede própria**: `Obj_CollideSegs` que não resolve o contato em 30 passadas devolve o
  jogador a `g_CollideSafeX/Y` (FFEE9C/FFEE98). Teleporte que termina cruzando segmentos (ex.: SentinelsB1,
  descer com carga 7: para em y 324 dentro do piso) volta ao ponto de partida por aí, também sem dano.
- **Blocos sólidos do mapa não são a colisão**: a colisão é por segmentos; o bit $4000 do bloco é o que para
  projéteis (e o desenho da parede). Ex.: SentinelsB1 bloco (45,10) é sólido no mapa e não tem chão de segmento
  (o Nightcrawler cai através dele). A vigia usa o mapa porque "dentro da parede" é o que se vê.
- Medido (`teste_poderes`): SentinelsD1 parede de 1 bloco (x 928-959): original para em 907, mod chega a 1067 no
  chão; teto (bloco y 352-383) atravessado, fica em cima (y 352); SentinelsB1 piso (y 224-255) atravessado para
  baixo com carga 9, pousa em y 448; começo de SentinelsD1 para cima (para no bloco do teto) e para a esquerda
  (x negativo, fora do mapa): volta a (80, 1056) em 8 quadros, mesma vida e vidas.

**Magneto** (até a v0.14, voa com A seguro no ar; **na v0.15 é o segundo C**, ver "Magneto da v0.15"): `Magneto_AirSteer` $1CDB32 (slot +$8A). No original A no ar liga/desliga o
flutuar (animação `Tbl_MagnetoAnim`; `Magneto_HoverDamp` freia -v/8 e balança). Gancho `MagnetoAr` em $1CDB3E:
A apertado agora começa (como o original); flutuando, A seguro mantém e o direcional dá aceleração em +$1E/+$20
até `VOO_VEL` ($280 = 2,5 px/quadro; diagonal $1C4) com no máximo `VOO_ACEL` por quadro; sem direção, o
`HoverDamp` do original; A solto cai pelo caminho original ($1CDBC0, limpa +$44). Limites: não sobe acima de
y mín. da câmera + 64, não desce abaixo do fundo, não passa das laterais (±16 px). Parede e teto pela colisão do
jogo (SentinelsD1: sobe até o teto em y 952 e para). O tiro no ar (B) são os estados `Magneto_StateAirShot`
$1CDEB2 / `StateAirShotEnd` $1CDDA4, intocados: ele dispara, volta ao flutuar e continua voando. Medido em 30
quadros: cima -63, baixo +61, lados ±61, diagonal (46, -46); original 0 (só balança); solto, cai 93 px em 40 q.
Vale para o P2 (controle 2).

**Magneto da v0.15** (`patch/main.asm`; teste `teste_magneto.py`). Lido na disasm (`ref/xmen2-pc/game/c/`) e medido no mdtest.
- A classe do jogador é a tabela de métodos $11379A; só ela aponta para `Magneto_AirSteer`, e nem o chefe ($035B5C) nem
  o EVILMAGNETO ($099EF6) a usam. Dos dois, só se compartilham rotinas não alteradas (animações e `Magneto_SpawnShot`).
- Ele não tem pulo duplo: +$92 = `XPlayer_CanDoubleJumpNo`. O segundo C estava livre.
- **Voo:** `MagnetoAr` começa com C no latch (aperto no ar) e segue enquanto C está seguro. Objeto +$E0.b
  (`MAG_ARMADO`) = o C seguro foi apertado no ar; assim o voo volta depois de esquiva, golpe ou tiro sem novo aperto.
  Zera ao soltar e ao sair do chão (`MagSaiuDoChao`, slot +$8E, depois `XPlayer_LeaveGround`). O corte do pulo
  (movimento.asm) não vale voando. O toque de C perto do chão freia a queda; ao soltar, o buffer de pulo recomeça.
- **Bola = bomba de fluxo** $FFE7AC, classe $159AB4, $102 bytes: +$8/+$C posição, +$8C velocidade, +$8E aceleração,
  +$92 ângulo em graus << 8 (long), +$68 vida, +$FE segura, +$FF forte (vida > $700: raio 160 px e dano 4, senão 65 e 2),
  +$100 fase (0 voa, 1 implode, 2 pronta, 3 explode, 4 fim). Reta, não guiada, atravessa parede e inimigo; só a explosão
  machuca. Do soltar ao estouro são ~82 quadros (32 + 49), com ela parada. Magneto +$BE = a bola dele, +$BC mira (0-9).
- **O que limitava:** +$6E = 45 quadros a 2 px = 90 px (`FluxBomb_StartHeld` $158FE4, `StateHeld` $159030). Agora
  `BolaSegura` ($15903A, 12 bytes): continua se o dono (P1 ou P2 com a classe e +$BE = ela) segura o A e ela está a mais
  de `BOLA_BORDA` 8 px da borda da vista (`WS_NEGM`/`WSV_DIR`), só no eixo em que anda: em 2P ele voa no alto da tela
  com a mão fora da vista, e conferir y na bola horizontal a estourava na hora. Golpe no Magneto solta a bola
  (`Magneto_TakeDamage` $1CEBCC, do original).
- **No ar:** slots +$C6/+$CA/+$CE ($113860-$11386B) -> `MagBolaAr`; estados `EstBolaLanca` (4 quadros) e `EstBolaFim` (10), com as
  animações do tiro no ar e o voo rodando (`MagVoo`, sem virar). Depois ele fica livre com a bola fora. Para baixo
  (miras 0 e 9) não existe no `Magneto_BombOrigin`: `BolaCria` usa a mão do tiro (±20, -18) e 270 graus.
- **Blocos quebráveis no Wide:** `FluxBomb_HitTilesInArea` só via 12 colunas a partir da câmera; `BolaColunas` ($158658) inclui
  as margens. Teste: BaniMazaB2, bloco (40, 21), $1208 -> $1209, em x -28 da tela (na v0.14 não quebrava).

**Cyclops** (raio cruza a vista): o raio são peças de sprite de um registro por direção e nível de força
(`Cyclops_StartBeam` $1E2CFC). Registros (ponteiros na tabela de saltos, `$200 + jt + 2`): jt $4A4A/$4A82
diagonal baixo, $4A52/$4A8A diagonal cima, $4A5A/$4A7A baixo, $4A62/$4A92 cima, $4A6A/$4A72/$4A9A reto (o $4A9A
é o reto em pé, `Cyclops_StateGroundAim`). Nível: +0/+1 origem, +2/+4 listas A/B (peças de 8 bytes: x, y,
grupo+espelhos, tamanho, tile), +6/+7 quantas (byte com sinal), +9 tipo do ataque, +$C direção, +$D comprimento
da sonda (byte; reto 212-216, vertical 138, diagonal 118-130). `Cyclops_DrawBeam` $1E1604 sonda o mapa
(`Tile_TestAt` máscara $7800) a cada 20 px (10 na diagonal) até o comprimento e corta desenho e acerto; as duas
listas piscam alternadas (`Cyclops_BeamVBlankFlicker`). Mod: registros novos (`patch/raio_cyclops.inc`, gerado da
ROM por `patch/gerar_raio.py`) repetem o grupo do meio até `RAIO_ALCANCE` (440 px) com a ponta no fim, +$D = $FF
e comprimento na word +$E; a sonda nova (`SondaRaio`, $1E16EA) para na parede (liga +$90 bit 5, como o original)
ou na borda da vista (`VISTA_*`, sem bit). Desenho cortado em `VISTA_ESQ-32`/`VISTA_DIR` ($1E182C/$1E1832) e no
máximo `RAIO_SPR_MAX` (68) sprites na tabela ($1E1848; o original enchia até 80). Medido: reto chega a x 321-323 da
tela (borda 320), cima e diagonal a y -3..-13 (topo 0), na Sibéria, BaniMazaB2 e SpaceB1.

**Raio em degrau (bug da v0.2, corrigido em 14/12/2026)**: nos níveis 1 e 2 (nível = +1 com vida >= $701, +1
com o medidor cheio, `playerFlags` $800) o original alarga o raio até a ponta, e entre os grupos do meio há um
pouco de y no reto (A +1/B +2 no nível 1, -5 no nível 2) e de x no vertical (+4 no nível 2). O `gerar_raio.py`
repetia o passo (dx, dy) inteiro do antepenúltimo para o penúltimo grupo: a cada cópia (56 px) o raio subia ou
descia, e A e B em ritmos diferentes, daí o degrau. Correção: o passo das cópias só no eixo (reto dy = 0,
vertical dx = 0; diagonais já em 45 graus). As duas listas A e B são desenhadas no mesmo quadro (a V-int só troca
um link para piscar um grupo), todas com a mesma origem (`x - câmera` do quadro), então câmera e núcleo não
entram. Teste: peças do raio na tabela de sprites da RAM ($FFE226, slots de `g_BeamFlickerNew[1]` $FFE991 até
`g_BeamFlickerSpr[3]` $FFE99B); cada tile repetido além do grupo do meio (reto x >= 100 do olho, vertical y >= 80,
diagonal x >= 82) tem um só y (reto) ou x (vertical), ou até 2 valores de x+y/x-y (asas da diagonal).
O registro está na ROM, e o `md.r8` do mdtest não lê a ROM: o teste lê a direção (+$C) no arquivo.

**Gambit**: cartas (`Gambit_UpdateCard` $1CF432) já iam até 50 px fora da vista (somem em x 374-380 de tela) ou
ao bater em inimigo/parede (`Gambit_CardCollide`); só a borda direita virou `VISTA_DIR` ($1CF490) e a esquerda
fica pronta para o passo 4 (`if VISTA_ESQ <> 0`: ganchos em $1CF4EE e $1CF642). Espera: `XPlayer_StateStand`
$1F383A sorteia `Rand_Next` (0-$FFF) quando a animação de parado acaba; acima de registro+$26 toca registro+$44.
O Gambit tinha $1B58 (nunca); agora `GAMBIT_ESPERA` $ED5 (o valor do port do crabsmack): em 60 s parado, 850
quadros de espera (original 0). A animação ($1CEC6E) é a mesma do "olhar para cima".

## Vista larga e câmera do passo 4 (14/12/2026)

Código em `patch/wide.asm` (incluído no fim do `main.asm`; `-D SEM_WIDE=1` monta sem ele) e
`patch/wide_cortes.inc`/`wide_tabela.inc`, gerados por `patch/gerar_wide.py` a partir da ROM original.
Mapa: lista de pontos de largura do port do crabsmack (`ref/xmen2-pc/docs/NOTES.md`, "width sites").
Teste: `testes/teste_wide.py`.

**Núcleo Wide**: 40 px a mais de cada lado (tela x = mundo x - câmera + 40; sprite: tela x = X - 88,
no normal X - 128). X de sprite tem 9 bits: fora de 0..511 dá a volta.

**Detecção** (`DetectaWide`, gancho em Game_Main `$0054A2`, antes de `Sys_InitHardware`): dois sprites 8x8
sobrepostos em X 460 só são desenhados no Wide, e só desenhados ligam o bit 5 (colisão) do status da VDP.
Sonda de controle em X 40 (fora das duas telas): o MAME conta colisão fora da tela, então só é Wide se
X 40 não colide e X 460 colide. Medido: GPGX normal $838C (sem colisão), Wide $83AC; MAME (mdtrace) dá M = 0.
O núcleo Wide desenha **25 sprites por linha** (bit 6 do status liga com 26; o normal liga com 21; ROM de
teste com N sprites numa linha). Sem o mod a margem não existe: tudo some/nasce nas bordas de 320.

**RAM do mod: `$FFFF00-$FFFF7F`**. Depois da fila de DMA (`g_DmaQueue` $FFFA5C, $18 bytes por pedido, sem
limite no `VDP_QueueDma`): cabem 49 pedidos, o máximo medido nas 23 fases e chefes no Wide foi 9.
`mdghidra faixa FFFC00 FFFFFB` só acha o EntryPoint em $FFFFF8. O `teste_wide` confere a margem e o
mágico ($5741 em $FFFF1A) a cada quadro. Variáveis: ver o topo de `wide.asm` (`WS_M` $FFFF00, `WS_NEGM`
$FFFF02, `WS_WIDE` $FFFF04, câmera $FFFF08-$FFFF18) e `wide_cortes.inc` ($FFFF40-$FFFF7F: cada constante
de largura vira `base + mult*M`, preenchida no boot por `WsPreenche` a partir de `WsTabela`).

**Pontos alterados** (todos com M = 0 dão o valor original):
- Cortes de desenho (`cmpi #K` -> `cmp (VAR).w`, mesmo tamanho), 118 remendos gerados: 017506, 01C282,
  026AA0, 037BFE, 039E94, 03A2F4, 04E3F6, 04E644, 077988, 0ABF3A, 0BA8FA, 0BEA74, 0BF680, 0BFE6C, 1182D4,
  11BE72, 11E9CC, 1219FE, 1375DA, 13DBD8, 13E14A, 13E6EE, 13EE20, 158AF8, 158C0E; à mão: $04E468/$04E584/
  $04E6E2 (esquerda calculada, `WsEsqDx`) e $111CD6 (x numa variável da pilha, `Corte111`).
- Emissores de sprite ($60/$1C0 de hardware): 1FB6D6, 1FB9B8, 1FBC76, 1FBE1A, 1FD5A0. `Spr_Draw`
  `add.l #$140` ($1FB3EA, $1FB4E6): no Wide sempre corta peça por peça (o teste "inteiro na tela" usa a câmera).
- Ativação (só o lado direito, como o port no R6): 05B750, 05B8E2, 05B9A6, 05BE14, 081D74, 0BFA20, 11D2E8,
  1340F0, 1F1A50; as 8 janelas que `Level_Load` grava (nascer/sumir/ativar/desativar, $1F9BCC...).
- Faixa estreita do streamer (`g_MapStreamNarrow` -$13F0, `g_BgNarrow` -$13EE): $1F98DE, $1F5AC0, $0FCC72
  gravam 0 no Wide (plano inteiro). `Map_StreamColumns` $15F1F8: `StreamA` $15F230 / `StreamB` $15F2FE somam M
  na distância, margem $B8-2M ($15F272, $15F346): plano desenhado de câmera-144 a câmera+368.
- Câmera presa aos limites (`LimitesX`: mín+M, máx-M; faixa menor que 2M = o meio): 7 lugares iguais
  ($00FC22, $0AD6B8, $0FC7C2, $10B7C4, $1F5854, $1F5F94, $1F6100) e `Cam_TrackPlayer` ($1616E6). Os que
  calculam o limite (`- $140`) ficam: dão a faixa da câmera de 320. No Wide a câmera para 40 px antes da
  borda da fase (a vista mostra até a borda).
- HUD: $1FA204 ($A5), $1FA24A ($8F), $1FA28C ($97), $1FA306 ($17A), $1FA34C/$1FA390 ($1A1), $1FA3F4 ($16D),
  $1FA434 ($191): vai para as bordas da tela de 400.
- Sprites que dão a volta: `LimpaSprites` (antes de `g_DmaFlushReq` em Level_FrameLoop $1FA67C) zera o y de
  quem está fora de 0..511.
- **Chefe Magneto** (`MagnetoBoss_StateWaitCamera` $0377D6): espera `g_CameraX >= $750` e trava a zona 5
  em $750. No Wide a câmera para em `g_CamMaxX - 40` = 1848 < $750 (1872) e ele esperaria para sempre (o
  "bug do chefe Magneto com widescreen"). `MagnetoEspera` ($0377E0) usa min($750, limite com margem) e a zona
  é travada nesse ponto ($0377F2). O roteiro dos testes não chega a esse estado (o original a 320 também
  não: fica no vaivém do chefe); conferido por leitura e sem crash nos 4 chefes.
- **FarAcolyte** (`FarAcolyte_StateWaitOnScreen` $017AF4): invisível até chegar perto do meio da vista, então
  entra deslizando da borda esquerda da câmera; `AcolitoCasa` ($017B88) usa câmera - M.
- Raio do Cyclops e cartas do Gambit (passo 3) leem `WS_NEGM`/`WSV_DIR`/`WS_CARTA` em vez das constantes.
- Voo do Magneto (passo 3, `g_CamMaxX + 320 - VOO_BORDA`) ficou: é a borda direita da **fase**, não da vista.

**Câmera nova** (`CameraMod`, troca `Cam_ApplyPos` $160FFE, vale nos dois núcleos; `CAM_MODERNA 0` volta à
original): alvo = o do jogo (o ponto entre os jogadores com zona morta em 2P, `Cam_TrackBoth` $16103C; o
jogador com molas e beiradas em 1P, `Cam_TrackPlayer` $16136E) + look-ahead (desde 15/12 o da "Câmera nova 2",
abaixo; lado pelo bit 4 de `$2E` do ator = virado à esquerda; queda e subida pela vy em `$18`).
Se o jogo (cena, arena, script) mexeu em `g_CameraX/Y` desde o último quadro, a suavização parte de lá
(`CAM_REAL_X/Y` $FFFF20/$FFFF22). Suavização 24.8 (passo = distância*6/16, no máximo
16 px/quadro; alvo a mais de 96 px vai direto). O jogo ainda mantém os dois a no máximo 282 px um do outro
(`XPlayer_TetherToPartner` $1F0582): cabem nos 400.

**Medido no Wide** (`teste_wide`, Wolverine, roteiro do `medir_fases`): 23 fases e 4 chefes 1P/2P sem erro no
plano A nas faixas, nenhum objeto colocado nascendo dentro das faixas (tiros e itens nascem onde o pai está),
maior passo da câmera 16 px/quadro, jogadores sempre nos 400 px (exceto 2P na arena do Apocalypse, que o
original a 320 também tem). Sprites por linha: a vista larga mostra mais objetos e passa do limite de 25 em
cenas cheias (CloneA1, Apocalypse e Tusk em 2P), como o mod no núcleo normal já passa do de 20 (e o original
na CloneA1). Esconder sprites fora da vista não ajuda (medido: 0 linhas a menos); rodízio da ordem trocaria a
prioridade entre sprites: não feito.

**Streamer com atraso (CloneA5), causa achada em 15/12:** só no atalho do `teste_clone`, que liga o modo dos clones
com o gancho de câmera do chefe ($088112) ainda instalado. Os dois usam `g_SceneVar3B20` ($FFC6E0; o modo dos clones
guarda ali um ponteiro), o scroll cresce $3C0 por quadro e o primeiro movimento redesenha ~1900 colunas (79 quadros
parado, também na v0.11). Na luta de verdade (robô, 1P e 2P, 2 núcleos, v0.11) a câmera do chefe é solta antes. `SaltoStream` (gancho em
$15F1FC, dentro de `Map_StreamColumns`) corrige a causa: coluna ou linha desenhada a mais de 704/384 px do scroll é trazida
para perto, e no máximo um plano é redesenhado. `teste_clone` passa sem alteração; casos `salto` e `lixo` do `teste_camera`.
Testes do passo 2: o golpe da Psylocke no `teste_ajustes` usa o MAINTROBOT mais perto.

### Câmera nova 2 (15/12/2026, `wide.asm`; substitui o look-ahead do passo 4)
`CameraMod` (hookjmp em $160FFE) calcula a vista; `CamEnvolve` faz o mesmo nas cenas com apply próprio: SiberiaB1 $0FC78A,
SavageA2/A3 $0AD674, CloneA5 depois do chefe $09B8A0. Continuam com a câmera do jogo: x travado (+$4A bit 0), parede
escalada, câmeras de roteiro, SavageA4 $0B632E, SpaceA1 $10B7A0 e o chefe da CloneA5 $088112.
- **Lado:** só muda em estado livre (`MvLivre` + `TabCamLivre`: $1F0A48, Beast $183E1A/$183BAE, Psylocke
  $1B976C/$1B947C, Wolverine $1979A4/$19777E), escalando, no dash, mirando ou com o Magneto. Golpe não vira a câmera.
- **Olhar nativo** (+$5C da câmera; 128 px para baixo, 32 para cima) é zerado e trocado pelo do mod.
- **Cima no chão só rende 32 px:** o herói já fica com os pés na linha 192 de 224. No ar vai até 80.
- **RAM:** `CAM_LADO` $FFFF26, `CAM_MIRA` $28, `CAM_PARADO` $2A, `CAM_SEG` $2C, `CAM_SEGD` $2E (1 byte por jogador),
  `CAM_PASSO` $30, `CAM_PROP` $31 (0 começa, 1 x do jogo, 2 x próprio), `CAM_BASEX` $32, `CAM_VOLTA` $34.
- **Atacar não mexe no olhar nem na mira (v0.13):** na v0.12 o ataque saía de `TabCamLivre`, zerava `CAM_PARADO` e
  `CAM_SEG`, e o disparo zerava a carga (+$9E); a vista voltava ao neutro a cada golpe, em todos os X-Men. Agora, fora do
  comando no chão (`.ataque` em `CamJogador`), o olhar que já valia fica e o que ainda contava recomeça (atirar não
  inicia movimento). A mira fica em `CAM_FICA` $FFFF36 (2 bytes) enquanto a direção estiver presa, sem tolerância;
  soltar, trocar de direção, andar ou pular a desfaz. `CAM_FICAR` $FFFF38 (2 bytes): 1 = mira feita no ar. Investida do
  Wolverine: estados $19767C e $004ECA no ar contam como ataque parado.
- **Magneto, voo e queda com baixo (v0.18):** `CAM_MAG` $FFFF3E (byte por jogador; a RAM $FFFF00-$FFFF7F do mod está toda
  em uso agora): bits 0-3 quadros com A ou B seguro (até `MAG_ESPERA` 6), bit 4 = caindo com baixo neste quadro, bit 5 = no
  anterior, bit 6/7 = voo guardado para baixo/cima. Em `CamJogador`, `.outros` (só o Magneto, personagem 6): A ou B por 6
  quadros e uma direção = mira (`.mirando`, a mesma dos outros); no chão, baixo vai para o agachado. Voando = no ar com
  objeto +$E0 (`MAG_ARMADO`) diferente de 0: a última direção vertical do direcional, sem A nem B, fica guardada
  (só lados = neutra) e vale como mira até ele pousar ou soltar o C; não grava `CAM_FICA` (não fica depois do pouso).
  Em `.poemira`, sem mira, qualquer X-Man no ar, caindo (vy > 0), com baixo seguro, fora de escalada, da queda lenta de
  roteiro $1F2572 e da investida do Wolverine ($19767C/$004ECA) ganha mira 1. Na mira para baixo com o bit 4, o pé fica
  na linha `QUEDA_PE` 96 em vez de `VISTA_PE_MIN` 64 (caindo, o herói tem ~88 px: 64 cortava a cabeça). Em queda longa
  (1P, `CAM_CAI` > `QUEDA_CURTA`) vale a da queda longa, que mostra mais. Pouso com baixo seguro depois do bit 5 emenda no
  olhar para baixo, como depois da queda longa. Em 2P tudo isso é mira (`CAM_MIRA`), com os limites do parceiro.
- **Agachado espera 1 s (v0.18):** `CAM_SEG` (byte por jogador em $FFFF2C) agora satura em `LOOK_ESPERA` 30 para cima e
  `LOOK_ESPERA_B` 60 para baixo, conforme `CAM_SEGD`; `.olhar` e `.conta` em `CamJogador` usam o limite da direção. Em
  `.ataque`, contagem abaixo do limite da direção é zerada: para baixo, golpe ou poder recomeça o segundo; para cima é o
  mesmo de antes (30), sem mudança desde a v0.13. Pousar de queda longa com baixo preso grava 60 (emenda direto, como na v0.13). Em 2P cada um tem a sua
  contagem: o golpe de um não zera a do outro.
- **Queda longa (v0.13):** `CAM_CAI` $FFFF3A (2 bytes) conta os quadros com vy >= `QUEDA_VY` $300 (o voo do Magneto desce a
  $280 e fica fora; a queda lenta de roteiro, estado $1F2572 da CloneA2 e da AvalonA2, também). Passou de `QUEDA_CURTA`,
  o look-ahead vai até o pé na linha `QUEDA_PE`. A queda chega a 16 px/quadro (vy $1000), o mesmo teto da câmera, e
  a suavização atrasa 10/6 de vy: `CAM_AVANCA` $FFFF3C (word, px) soma esse atraso ao alvo e o teto sobe para
  `QUEDA_VMAX`. Altura dos X-Men caindo, do pé ao cabelo: até 88 px (`VISTA_PE_MIN` 64 cortaria a cabeça). O HUD fica
  embaixo. Pousar com baixo preso entra direto no olhar para baixo. RAM livre agora: $FFFF3E-$FFFF3F (na v0.18, `CAM_MAG`).
- **Trava da arena soltando:** no mesmo quadro o jogo atualiza a câmera 2 vezes (AvalonA4: 1 + 16 = 17 px). O
  `teste_wide` aceita até 2 px a mais só nesse quadro.
- **O que fica atrás do herói sai da área ativa mais cedo:** ele fica a 96 px da borda de trás também parado (no
  original, só correndo). Porta, barreira e chefe atrás dele podem não estar ativos até ele virar.

**Espelho das faixas nas telas fixas (acabamento, 14/12/2026)**. No Wide, nas telas fixas, as faixas de 40 px
mostravam o plano dando a volta (as imagens ocupam as 64 colunas; no Cerebro, o rosto do Xavier à esquerda).
Agora cada faixa mostra as 5 colunas da borda da imagem 4:3 espelhadas, como pedido em teste.
- `EspelhoFaixas` (wide.asm), chamada na entrada do `NovoWaitVBlank` (main.asm, passo 1), no fio principal: a
  V-int mexe no endereço da VDP, então cada linha roda com ela mascarada. Lê a rolagem H da linha 0 do plano em
  `$F400`/`$F402`, c0 = ((-hs) & 511) >> 3; para as 32 linhas copia as colunas c0..c0+4 para c0-5..c0-1 e
  c0+35..c0+39 para c0+40..c0+44, em ordem invertida e com o bit $800 (espelho H) trocado. Um plano por chamada
  (`FX_VEZ` $FFFF24 alterna; a paridade do VBlank não serve: na AvalonA2 o laço anda a cada 2 VBlanks e o plano B
  nunca era refeito). ~14 mil ciclos por chamada; imagem nova chega às faixas em até 2 quadros.
- Onde roda: `TabFixa` por `g_SceneIndex` ($FFCC64): 1 = tela fora das fases (Cerebro, logos, título, demos não:
  a demo troca a cena para a da fase, seleção, FinalText, créditos, game over); 2 = sala de 320 px (13
  AvalonA2); 0 = fase (nada muda). A AvalonA3 (15) ficou de fora: tem 384 px, então no Wide as faixas mostram
  32 px de fase de verdade e só 8 px dando a volta; espelhar trocava parede real por espelho (o `fase_15_1`
  do `teste_wide` acusou 3392 células). Os 8 px ficam. Só no Wide (`WS_WIDE`).
- **Tipo 3 (v0.19): FinalText (44) e créditos (45) com faixas pretas.** O espelho repetia o texto do fim nas faixas
  ("IW", "ONA"; visto em teste). `PegaSeg` dá 5 células do tile `FX_VAZIO` ($7A1, VRAM `$F420`) em
  vez de ler a borda; o tile é regravado zerado em cada chamada. Medido na $B78E nas duas telas: o tile 0 **não** é
  vazio (lixo: $4178..., $86C0...), `$F400-$F7FF` todo zero (rolagem de tela inteira, reg $0B = 0; só $F400-$F403
  em uso), cor de fundo reg 7 = 0 e CRAM 0 = $000 (preto). Com tile 0 a faixa ficava cinza/verde.
- Medido (14/12): todas essas telas usam rolagem de tela inteira, planos A $E000 e B $0000, 64x32; rolagem 0 nas
  telas fixas e 0 na AvalonA2 (espelho exato). Num teste com a AvalonA3 espelhada, andando, o
  espelho fica um passo atrás por 1-2 quadros quando a câmera cruza uma coluna (o streamer reescreve a coluna).
- Sprites: nas telas tipo 1, `EscondeFaixa` põe y = 0 em quem fica inteiro numa faixa (x de hardware 88..127 com
  a borda direita até 128, ou 448..487) na `g_SpriteTable` ($FFE226) antes da V-int mandar. x < 88 não aparece
  nem no Wide (x = 0 é máscara de linha: fica). Nas fases e salas não mexe. Headless não achei sprite parado nas
  faixas em logos, título, demos e seleção (original e mod, 100/400/500%); só os da fase no quadro da troca de
  cena (1 quadro). O que apareceu em teste na v0.1 pode ter sido pedaço do plano dando a volta.
- Savestate do GPGX 1.7 (para testes): depois da VRAM vêm CRAM ($80), VSRAM ($80) e os registradores da VDP
  ($20): `VRAM_NO_STATE + $10100` (achado procurando $38 $34 .. $78 dos registradores 2, 3 e 5).

**Framerate do título (14/12/2026)**: medido no Wide a 100/400/500%, original x mod: a animação do título troca a
tela ~25 vezes por segundo nos dois (a cada 4 quadros, com piscadas a 1 e 3 quadros), igual no núcleo normal. É o
desenho do original. Nada do mod roda a mais no título: trace de 60 quadros no MAME, só o `NovoWaitVBlank`
esperando (22.773 instruções no mod, 23.073 no original). Custo no PC por quadro: título 0,85 ms (mod) x 0,98 ms
(original) a 500%, menor que o da Sibéria. O aparelho de teste roda o núcleo Wide com **overclock 500%** e 10 colunas extras
(400 px, padrão): `RetroArch/config/Genesis Plus GX Wide/Genesis Plus GX Wide.opt`.

## Vista larga não ligou no aparelho de teste (bug da v0.14, corrigido em 15/12/2026; sai na v0.15)

Em 2 savestates de teste (cenas 21 e 0) `WS_WIDE` = 0 e
`WS_M` = 0: o mod rodava como 4:3 dentro dos 400 px (Sibéria com lixo nas laterais, HUD 40 px para dentro). Dois defeitos na sonda do `DetectaWide` (`WS_ST` $FFFF06 guarda o status das duas sondas, X 40 e X 460):
- **$8C8C, Frameskip:** quadro pulado pelo núcleo não é desenhado e não liga a colisão. O `.opt` do aparelho de teste tinha
  `frameskip = "auto"` (pula com o áudio perto de faltar); pulados os 4 quadros da sonda em X 460, M fica 0 até reiniciar.
  Que foi isso no aparelho é dedução (configuração + mesma assinatura no `mdtest`), não medição lá.
- **$AC00, reset no meio da fase** (achado pela seção do Magneto): a sonda de controle (X 40) via colisão e achava que era o
  MAME. A sonda começava no meio de um quadro. Causa provável: sobra dos sprites do jogo naquele quadro; não isolei, mas
  começar no VBlank zerou as falhas.
- **Correção (`WsSonda`):** espera o VBlank, limpa o status e põe 30 sprites na linha 80, abaixo da sonda. O bit 6 (excesso de
  sprites, liga nos dois núcleos) prova que o quadro foi desenhado; cada sonda só decide com ele, depois de no mínimo 4
  quadros e no máximo 180 (3 s). Boot normal: 2 quadros a mais. Com o áudio faltando o tempo todo: 122 quadros.
- **Teste `teste_sonda.py`:** simula o Frameskip pelo callback de áudio do libretro (env 62). Wide, 100% / 500%, certos na
  v0.14: ligar com Frameskip 4/20 e 4/20; resetar 106/120 e 105/120; resetar com Frameskip 20/120 e 25/120.
  Com a correção, a 100, 400 e 500%, em cada núcleo: ligar 1/1, ligar com Frameskip 60/60, resetar 300/300, resetar com
  Frameskip 300/300; o normal nunca ligou a vista larga. MAME: continua M = 0.
- Os 2 quadros a mais do boot mudam o X-Men sorteado nos testes. Com o Gambit, `falha37` do `teste_progresso` falhava também
  na v0.14: o B do teste fazia o golpe dele acertar o botão do elevador (`$10B6BE`, inverte o sentido). Era o teste; agora
  ele só aperta B depois que a derrota começou (7 X-Men, 2 núcleos, 100/400/500%: 42/42; a v0.9 continua falhando).
- Savestate feito com M = 0 continua com M = 0. Contorno na v0.14: Reiniciar no RetroArch, ou Frameskip desligado.

## Troca dinâmica do passo 5 (14/12/2026)

Código em `patch/troca.asm` (incluído no fim do `main.asm`; `SEM_TROCA` desliga), arte em `patch/rostos.inc`
gerada por `patch/gerar_rostos.py` (roda a ROM original até a seleção da cena 18 e recorta da VRAM).
Teste `testes/teste_troca.py` (6 botões, 3 botões e Wide) e `testes/teste_sorteio.py`. `xm2.entrar` passa pelo
título quando o boot cai no logo (mod) e direto quando cai na Sibéria (original).

### Sorteio da Sibéria (bug da v0.1, "sempre Gambit")
**Passo 6:** o boot pelo logo/título descrito abaixo saiu; o jogo abre direto na Sibéria e a variação vem da SRAM
(ver "Save do passo 6").
- O original sorteia o X-Men do boot em `SiberiaB1_InstallHooks` ($0FD614): semente = contador V da VDP
  (`$C00008`) num ponto fixo do boot + `g_AttractDemoNum` → `Rand_Seed` → `Player1_StartLife` (Rand % 6).
  Num console o contador V varia; **no emulador ele é determinístico** para a mesma ROM, núcleo e CPU Speed.
  Medido: original normal 100% = Beast, Wide 100% = Gambit; mod v0.1 normal 100% = Gambit, Wide 100% = Beast,
  Wide 500% (o aparelho de teste) = Gambit. A própria original também sai sempre igual no emulador; qualquer byte
  mudado na ROM muda o X-Men. Não é bug do mod, é o sorteio do jogo sem entropia no emulador.
- Correção da v0.1 (`SorteioSiberia`, sorteio de novo no primeiro botão) **trocava o X-Men na tela** (v0.2 no
  aparelho de teste: começava Gambit e virava o sorteado no primeiro segundo). Substituída em 14/12:
  - No boot o jogo cai direto na Sibéria de demonstração, cujo P1 nasce no quadro 146, antes de qualquer
    botão: no emulador não existe nada humano para sortear. O `JogoNovo` agora refaz o corpo do
    `Game_ResetPlayers` ($005C7C; ele termina gravando `g_ScnSiberiaB1` em `g_SceneIndex`) e, enquanto
    ninguém apertou START (`g_ProgressFlags` $FFC5A2 bit 1 desligado), escolhe a cena do logo
    (`g_ScnLogoAndDemo` $FFC676 = 48): o boot vai a logos/título, sem Sibéria de demonstração.
  - Pelo título o START liga o bit 1 e o `SiberiaB1_InstallHooks` sorteia com o P1 ausente. O gancho
    `NascerP1` ($0FD64E, 10 bytes: `move.l d0,-(a7)`, `Rand_Seed`, `Player1_StartLife`) soma à semente o
    VBlank, que recomeça a cada cena e por isso conta quanto tempo o título ficou na tela até o START.
    O P1 nasce já com o X-Men sorteado (classe e `$FFC644` no mesmo quadro) e não muda depois.
  - Tentativa descartada: deixar a Sibéria de boot sem P1 e criá-lo no primeiro botão
    (`Player1_StartLife` + `Players_PlaceAtStart(104, 728)`). A câmera escolhe o alvo só na montagem
    (`Cam_FollowPlayer`, alvo +$24 = P1 se presente) e ficava parada no canto (0,0), mostrando o céu.
  - O título só aceita um toque de START depois de aparecer (~750 quadros a partir do logo); apertar
    START repetido pula os logos. `teste_sorteio.py` acha o primeiro quadro aceito e aperta em 12 tempos.
- "Toda seleção vira Gambit" (v0.1): **não reproduzido** em normal/Wide a 100-500%, pads de 3 e 6 botões,
  boot e título. A seleção só confirma com START e o cursor só responde 18-30 quadros depois de aparecer
  (igual à original): quem aperta START seguido desde a Cerebro confirma antes e fica com o X-Men de antes.
  A seleção sumiu no passo 5.

### Ganchos
| Onde | Rotina | O quê |
|---|---|---|
| $1FA682 (44 bytes, Level_FrameLoop) | `EntradaMod` | no lugar do "START → pausa": escolhas pendentes, 2P entra, Z/START segurado abrem a fileira, pausa (menu em 2P) |
| $1FA39A (6) | `MostraPress` | o PRESS START do P2 (tile $7D0, y $148) passa a valer sempre que o P2 está fora, não só em `g_SiberiaIntro` ($FFC646) |
| $1F046E (6, XPlayer_DeathDone) | `MorteFim` | o X-Men sai do pool; quem morreu escolhe; sem livres e sem parceiro: `Scene_EndAfter(120)` + reinício |
| $005D2C (6, Game_SceneLoop) | `FimCena` | pool cheio a cada fim de cena; reinício pula para $005F10 (mesma cena, sem gastar vida) |
| $0656B0 (8, PlayerSelect_Run) | `SemSelecao` | rts: a seleção dentro das telas Cerebro com texto passa sozinha |
| $005EE4 (6) / $005EF8 (8), Game_PlayAttractDemo | `DemoLiga` / `DemoFim` | liga/desliga `XP_DEMO` em volta da cena da demo |
| $066F44 (8, PlayerSelect_RunScene) | `PulaSelecao` | cena de seleção vazia entre fases não roda (ver "Cenas entre fases") |
| $066F28 (8, CerebroClone_RunScene) | `PulaClone` | idem para a cena 38 (Cerebro Clone, roteiro 0) |
| $005C7C (8, Game_ResetPlayers) | `JogoNovo` | monta o pool (mágico $5850) e refaz o resto da rotina; cena = Sibéria (passo 6: o boot pelo logo saiu) |
| $0FD64E (10, SiberiaB1_InstallHooks) | `NascerP1` | semente + número da SRAM (passo 6) + VBlank se veio do título |
| DnaCheio (main.asm) | `DnaRevive` | revive o X-Men que morreu primeiro com $900 |

### RAM do mod ($FFFE80-$FFFEB3; o passo 4 usa $FFFF00-)
| End. | Tam. | Uso |
|---|---|---|
| FFFE80 | word | $5850 = pool montado (jogo novo); outro valor = mod desligado (demos também desligam) |
| FFFE82 | 7 words | vida de cada X-Men (0 = morto); `SincPool` copia a vida dos que estão em campo a cada passada |
| FFFE90 | 7 bytes | ordem da morte (0 vivo); FFFE97 = mortes desde o último pool cheio |
| FFFE98 | 2 bytes | `XP_PARADO` (P1, P2): quadros parado no chão, até 30 = troca liberada |
| FFFE9A | 2 bytes | `XP_ENTRA`: diferente de 0 = acabou de entrar ou trocar e ainda não agiu nem pousou |
| FFFE9C | 2 words | `XP_VIDAANT`: vida na passada anterior (caiu = tomou dano) |
| FFFEA0 | 2 bytes | pedido de troca guardado, v0.18 (6 botões: 1 = Z seguro desde um aperto; 3 botões: 1-19 quadros com START seguro, 20 = pedido, $FF = já abriu) |
| FFFEA2 | byte | bit 0/1: P1/P2 morreu e tem de escolher |
| FFFEA3 | byte | 1 = morreram todos, recomeçar a cena |
| FFFEA4 | byte | `XP_JUNTO` bit 0/1: P1/P2 pediu a troca com a fileira do outro aberta e ainda segura |
| FFFEA5-A8 | | fileira aberta (1) / menu 2P (2), cursor, jogador, trocas feitas (para os testes) |
| FFFEAB/AC | byte/7 | rostos na fileira e o X-Men de cada um; FFFEB3 item do menu |

### VRAM, paleta e sprites
- Paleta 1 igual nas 23 fases (jogadores e HUD); os retratos da seleção já usam ela: rostos com atributo $A000.
- Livres em toda fase (normal e Wide, 1P e 2P): $F280-$F3FF (tiles $794-$79F; a pausa do jogo usa) e
  $F780-$F9FF ($7BC-$7CF). $FB40-$FCFF ($7DA-$7E7) só em 1P (é do HUD do P2). O alocador vai até $DEE0.
  Rostos: $7BC/$7C0/$7C4/$7C8/$7CC/$79B e o 7º (Magneto, só em 1P) em $7E4. Barras e cantos $794-$79A.
- PRESS START do original: `HUD_Redraw` ($006584) põe a arte em $FA00 (tiles $7D0-$7D9) quando o P2 está
  fora; `Level_FrameLoop` desenha em y $148, x $16D/$191, aceso com o bit 4 de `g_FrameCounter`.
  O `TiraP2` chama o `HUD_Redraw` para a arte voltar.
- A fileira abre espaço no começo da tabela de sprites ($FFE226) deslocando a cadeia; guarda e devolve o HUD.
  X de hardware do meio da tela = 288 nos dois núcleos.

### Quando a troca libera (v0.14, 15/12/2026)
Tudo em `patch/troca.asm`:
- `ContaParado` roda a cada passada do laço da fase (no `EntradaMod`; por isso não corre com a fileira nem a pausa) e
  soma 1 ou 2 (`g_TwoPlayerStep` $FFC922) ao `XP_PARADO` de quem está parado. Zera com direção para os lados segura,
  A/B/C/Y apertados, vida menor que a da passada anterior, ou fora do `Parado`. Piscar (+$6A) não zera.
- `Parado`: +4 bit $1000 (no ar; inclui o voo do Magneto) e +6 bit $2000 (agarrado) em 0, A solto, +$16 (velocidade
  própria) 0, e +$5C = vtable +$A6 ou um dos estados da `TabParado`. No elevador ou plataforma o +$16 do jogador fica
  0 (a velocidade é a do pai, +$3A), então conta. O `CAM_PARADO` do wide.asm não serve: é da câmera.
- `LiberaTroca` (começo de fase, com g_LevelFrame $FFC7DC <= 2, e todo `PoeXMen`) enche o contador e liga o `XP_ENTRA`:
  enquanto ele está ligado, cair e os estados da entrada não gastam a liberação; só agir ou tomar dano. Desliga ao pousar.
  A seguro até 15 quadros (`TOQUE_A`) ao entrar é o toque que confirmou o rosto, não carga.
- `PodeTrocar`: contador cheio, `Parado` neste quadro, +$6A <= 0, e as proteções de antes.
- Dois jogadores: `OuveOutro` (a cada quadro da fileira) guarda em `XP_JUNTO` o pedido do outro e o esquece se ele
  solta; fechada a fileira, o `EntradaMod` atende (6 botões) ou o `PassaVez` começa a contar o START (3 botões).
- Fileira: `FILA_Y` (P1, rostos a 12 px do topo) e `FILA_Y2` (P2, fim das barras a 12 px da borda de baixo: telas 189-211),
  escolhida em `DesenhaFileira` por `XP_QUEM`. Cabe entre o HUD do P1 e o PRESS START em 4:3 e 16:9.
- Nos testes: baixar a vida pela RAM conta como dano (zera o contador), e matar sem pôr +$6A = 40000 deixa um inimigo
  recomeçar a morte.

### Buffer da troca (v0.18, 18/12/2026, build $6CB2, base $92C6)
Só o `EntradaMod` mudou (`patch/troca.asm`):
- `XP_SEGURA` ($FFFEA0, um byte por jogador) passou a guardar o pedido. **6 botões:** o aperto do Z põe 1; enquanto o Z
  segue seguro, cada passada chama o `PodeTrocar` e abre a fileira (modo 1, soltar o Z confirma) no quadro em que a troca
  libera. Soltar zera. **3 botões:** conta os quadros de START como antes; em 20 (`SEGURAR_START`) o valor fica parado e
  vira pedido, conferido a cada passada; ao abrir vira $FF. START solto com 1-19 pausa; com 20 ou $FF, não.
- O pedido some: ao soltar; na pausa (`.pausa` zera os dois jogadores e o `XP_JUNTO`, inclusive no menu da pausa 2P);
  quando o jogador sai de campo ou morre (`EmJogo` falso, ou o controle 2 inválido); no começo de cada cena (o mesmo trecho
  com g_LevelFrame <= 2 que libera a troca). Um Z que já estava seguro nessas horas não pede: precisa de um aperto novo.
- 2P: o `XP_JUNTO` de quem segurou durante a fileira do outro vira pedido (`XP_SEGURA` = 1) se o Z ainda está seguro;
  com 3 botões o `PassaVez` segue começando a contagem do START ao fechar. Quem já tinha pedido antes da fileira do outro
  abrir continua com ele, se não soltar. Liberados na mesma passada, o P1 abre primeiro e o P2 logo depois (passada seguinte).
- A troca abre na mesma passada em que libera: o `ContaParado` roda antes do laço dos jogadores.
- Sem sinal na tela nem som. Andar com o Wolverine deixa ~40 quadros de freada (estados $1F0A94/$1F31F0, fora do
  `Parado`) antes de contar: com o Z seguro desde a corrida a fileira abre ~70 quadros depois de soltar a direção.

### Profundidade de quem entra (bug da v0.16, corrigido em 16/12/2026, build $92C6)
Na v0.16 quem entrava pela troca às vezes aparecia atrás do cenário. É camada, não posição.
- **Campo:** objeto +$2E bit 2 = prioridade do sprite ($8000 no atributo, na frente do plano A). Também ordena a lista de
  desenho: `g_DrawNodes` $FFEEB4 (30 x $14), chave em +$10, com $400 quando o bit está desligado; nó do objeto em +$88.
- **Quem liga:** a fase, uma vez, ao pôr os jogadores no começo: SentinelsA1 (6), BaniMazaB2 (19), BaniMazaA2 (23), SpaceB1 (35),
  SpaceA1 (37), CloneA1 (39), CloneA5 (43). No fim da AvalonB2 (11) o `BigAcolyte_ActWaitPlayers` ($010B3C) liga depois de
  x $19C0 e para de conferir quando todos passam de $1A5E. Nas outras fases o bit é 0 de propósito.
- **Causa:** o Init que o `Player_SetCharacter` chama zera o objeto; a rotina só copia o bit do parceiro vivo. No original
  basta (só o 2P entra assim, com o P1 em campo). Na troca em 1P o bit sumia até o fim da fase. A BaniMazaB2 escapava: ela
  repõe o bit no quadro seguinte. Em 2P o erro era o oposto: quem estava atrás ganhava o bit do parceiro.
- **Correção** (`troca.asm`): `PoeXMen` guarda o bit (bit 31 de d4) de quem estava em campo, do parceiro ou do próprio morto, e
  `PoePrioridade` o repõe, ligado ou desligado, com `DrawList_SetPriority` (jt $4F7A). Vale para troca, volta da morte e entrada do 2P.
  Cartas, bomba e tiros copiam o bit do jogador ao nascer, então voltam junto.
- **Outros campos que a fase escreve no jogador:** +$90 bit $200000 (`XClone_LockArena`) é só "continua agachado", que o jogo
  zera ao ficar em pé. A camada +$42 volta ao pousar. Nada mais se perde.
- Teste: `teste_prioridade.py` (objeto, lista e tabela de sprites da VRAM; 22 fases, 1P e 2P, 2 núcleos; 17 falhas na $70AB).
  Na SavageA2/A3 a água sobe e fere sem parar (`g_WaterHurts` $FFC5EC, `Water_DrawHook` $0C0FD2), e ali a troca não abre; o teste a desliga.

### Rotinas do jogo usadas
- `Player_SetCharacter` $005FA2 (classe, jogador): vivo = Kill + Init no mesmo lugar; morto = no parceiro ou
  no centro da câmera; vida $700; Activate. Pode sujar d2-d4/a2 (guardar).
- `XPlayer_StateRejoin` $1F0834 copia o ponto seguro do **parceiro** (+$94/+$98/+$9A/+$C0) sem conferir se
  ele existe: em 1P copiava zeros e o X-Men ficava em (0,0). Sem parceiro o `PoeXMen` faz o resto dele à mão
  (x/y do próprio ponto seguro, `$FFC96E` = 1, estado = vtable +$9E PlaceAtSafePos).
- `XPlayer_StartDeath` $1F0334 (estado; os testes matam com +$5C = ele e vida 0). `Gambit_ClearCards`
  $1D0270, `Cyclops_ResetBeams` jt $4ACA, `MagnetoShots_Reset` jt $3DBA, `HUD_Redraw` $000262.
- Botões: bits 0-3 UDLR, $10 B, $20 C, $40 A, $80 START, $100 Z. `g_Pad1Raw` $FFFA58 (+2 = P2): $4000 = 6
  botões, $8000 = sem controle. Porta vazia que lê "tudo apertado" (MAME) é tratada como sem controle.

### Cenas entre fases (polimento depois da v0.7, 14/12)
Cada cena entre fases é uma tela Cerebro (`Cerebro_Run` $066B26: carrega a tela, intro opcional, roteiro de
texto em `g_SceneVar3B14` $FFC6EC, seleção se `g_SceneVar3B0A`). Levantamento pela `Scene_RegisterAll` ($0054C6)
e pelas funções de cena:

| Cena | Função | Texto | Com o mod |
|---|---|---|---|
| 1 | CerebroSentinels_RunScene $066E80 | intro + briefing (jt $F82) | aparece (sem a seleção) |
| 8, 18, 24, 34 | CerebroAvalon/BaniMaza/Savage/Space $066EA8-$066F08 | briefing (jt $F8A/$F92/$F9A/$FA2) | aparece (sem a seleção) |
| 38 | CerebroClone_RunScene $066F28 | nenhum (roteiro 0) | **pulada** (`PulaClone`) |
| 3, 5, 10, 12, 14, 16, 20, 22, 26, 28, 30, 32, 36, 40, 42 | PlayerSelect_RunScene $066F44 | nenhum | **pulada** (`PulaSelecao`) |
| 44 | FinalText | história do fim | aparece |
| 45, 46, 47 | créditos, Failure, seleção pós-morte | | como antes (a 47 não acontece no mod: sem vidas) |
| 6 -> 7 | sem cena entre elas | | |

- Antes: `SemSelecao` fazia a seleção voltar na hora, mas o `Cerebro_Run` ainda carregava a tela e fazia o
  fade de entrada e de saída: ~84 quadros de tela Cerebro vazia.
- Agora: com o mod ligado e `g_ResumeSceneIndex` ($FFC66E) < 0, `PulaCerebro` faz só o que o `Cerebro_Run`
  deixa para a fase seguinte (`Snd_StopAll`; `g_SceneIndexSet` = 0; índice do X-Men pelo
  `Player_CharIndexOf` (jt $42) para quem tem vida da cena; +4 dos objetos = 0; `g_PxHealth` -> +$68) e
  volta. O laço de cenas soma 1 e carrega a fase: da fase que acaba (já no preto) direto ao preto do
  carregamento e à fase seguinte, sem quadro aceso no meio (2 -> 4: 164 quadros pretos; o original mostra 84
  de seleção). Contador `XP_PULADAS` $FFFEE4 (word, testes).
- O save não depende disso: o `SaveTalvez` roda no laço da fase nova.
- **AvalonB1 (cena 9), corrigido em 15/12:** o jogo liga `g_SndMute` ($FFE954) até a câmera de abertura acabar
  (~460 quadros, `AvalonB1_CamHookFinish` $00FA24), e o `ModLigado` (e o `Movimento` do passo 7) usavam esse byte
  para reconhecer demonstração: o mod ficava desligado nos primeiros ~8 s da fase. Ver "Sinal de demonstração".

### Sinal de demonstração (`XP_DEMO` $FFFEE6, 15/12)
- As 4 demos (logo/título) saem todas do `Game_PlayAttractDemo` ($005EB8): ele liga `g_DemoActive`, liga
  `g_SndMute` ($005EE4), chama a cena e desliga o mudo ($005EF8). Ganchos `DemoLiga`/`DemoFim` nessas duas
  instruções ligam e desligam o byte do mod `XP_DEMO` junto; o `JogoNovo` também o zera (boot e fim de demo).
- Por que não o `g_DemoActive` sozinho: o START que pula a demo o zera (Level_FrameLoop $1FA654) e a cena
  ainda anda até acabar; o `Level_Run` também o zera no fim da fase. O `XP_DEMO` cobre a cena inteira.
- `ModLigado` = mágico $5850, `g_DemoActive` 0 e `XP_DEMO` 0. `movimento.asm` lê o `XP_DEMO` no lugar do
  `g_SndMute` (com `SEM_TROCA`, volta ao `g_SndMute`).
- Fases que começam mudas: só a AvalonB1 (varredura das 22 passagens no `teste_entre_fases`).

## Portões e trancas (bug da v0.9, 15/12/2026)

**Causa do travamento visto em teste (cena 6):** não era o Nightcrawler. `g_CamActive` ($FFC970) é zerado por
`Cam_DefaultUpdate` ($161816) e por `SpaceA1_CamUpdate` ($10B840) quando não há ninguém vivo, e só o `Level_Load`
liga de novo. No original a morte do último recarrega a fase; com a troca ele volta na mesma, e a câmera ficava
parada até o fim. Na arena da Sentinela o chefe cai, a câmera não segue e o elevador sobe fora da tela. Valia para
qualquer fase e qualquer X-Men (na v0.9 a morte do único em campo deixa a câmera morta em quase todas as 23).

### O que mudou (`troca.asm`, `main.asm`, `portoes.asm`, `bolsoes.inc`)
| Onde | Rotina | O quê |
|---|---|---|
| `PoeXMen` | `AcordaCamera` | liga `g_CamActive` e aponta a câmera para quem voltou |
| $1F0444 (10, XPlayer_DeathDone) | `MorteSolta` | `Obj_Detach` + `Timer_Free`: morto preso no elevador congelava a SentinelsB1; cada morte gastava 1 dos 30 timers ($FFF118, $16 cada, livre = $FFFD) |
| `PoeXMen` | `.noar` / `NoAlcance` | sem ponto seguro, ou ponto fora do alcance da câmera: entra no ar onde morreu (CloneA2, morte na queda do começo: ficava pendurado em (144, 8)) |
| `PodeTrocar` | | recusa a troca com o Nightcrawler entre o teleporte e o pouso e com o P2 caindo para fora da tela (+6 bit 7, que trava a câmera em y) |
| `FimCena` | `FaseFalhou` | cenas 7 e 37: quando o jogo mata todos e encerra a cena, ela recomeça (avançava de fase). Só conta como derrota com a contagem da fuga em 0 (`$FFC6FE`, cena 7) ou o elevador no fundo (`$FFC63C` = ponteiro, +4 negativo, cena 37); na v0.10 vencer o Deathbird e morrer até a cena acabar também recomeçava |
| $121AAE (6, BigBio_Draw) | `BigBioSemNinguem` | morrer no BigBio acabava a cena 35 e pulava para a 37 |
| $0E9E68, $0EC740, $0DC816, $010B3C, $122F64, $095CB2, $09B6A2 | `portoes.asm` | os portões de "todos passaram" contam morto como passou; agora esperam alguém vivo, com o pé no chão se está sozinho, e o Nightcrawler pousado |
| $0DC864 (20, Barrier) | `LadoBarreira` | o sentido de cada barreira da SentinelsB2 é fixo; o jogo o tirava de quem primeiro ficasse na altura dela |
| $112D34 (6, Deathbird_StateDiveLow) | `MergulhoDeathbird` | o mergulho baixo só acabava a 100 px do topo da câmera; se ela descesse no meio (pulo), ele subia para sempre e a fase não acabava. Defeito do original, onde a morte recarrega a fase. Agora o fundo do arco (+$18 <= 0) também acaba o mergulho |
| `PoeXMen` | `.semmodo` / `.escala` | o +$C0 só é modo de escalada em quem escala (vtable +$9E = $1F413E: Beast, Wolverine, Psylocke, Nightcrawler); no Cyclops e no Gambit é outro valor. Copiado para o Beast, ele "agarrava" o chão e ia para x -160, fora do mapa. Só os bits 4-5 passam, e só entre escaladores (igual ao `XPlayer_StateRejoin`) |
| $05C3C2, $05C3EE (Tusk) | `TuskEsperaP1/P2` | um na plataforma esperava o outro para sempre se ele saísse (REMOVE 2P ou sem X-Men) |
| `VigiaNC` | `ForaDaVista`, `EmBolsao` | o teleporte continua atravessando tudo; volta ao lugar de onde saiu se passa 60 quadros fora do que a câmera mostra ou para num bolsão fechado do mapa |

- Bolsões: `patch/gera_bolsoes.py` gera `bolsoes.inc` pela ROM original (espaço vazio sem ligação com o começo da
  fase): 23 retângulos em 10 cenas. Nenhum contém bloco com gancho de mapa (porta ou bloco quebrável). Ficam de
  fora a 41 (as salas são bolsões de verdade) e a 43 (a parede se abre depois dos clones).
- Campos novos no objeto do Nightcrawler: +$EC/+$EE (word) = x/y de onde teleportou.
- O resgate solta do chão antes (`Obj_Detach`, +$6C = 0, bits 0-1 de +$C0 = 0): o `SaveSafePos` roda antes do
  `PlaceAtSafePos` e gravava o lugar ruim como seguro.

**Barreiras da SentinelsB2 (classe $0DCAAA; a disassembly diz que nunca roda, mas roda):** postos (2096,160),
(1360,456), (399,704) e (1968,960); a de (384,192) nasce fechada. As 4 são passagem obrigatória (busca em largura no
mapa). Estados: $0DC816 vigia, $0DC9A0 fechada; +$96 = 1 fechada; +$90 = sentido (+1 quem foge vem da direita, -1 da
esquerda, só a de x 1968). O jogo gravava o +$90 na primeira vez que alguém ficava na altura da barreira: quem já
estivesse do lado de lá invertia o sentido, e ela fechava na volta, com ele do lado do começo. Reproduzido nas 4 pondo
o X-Men do outro lado pela RAM, na original e na v0.10; com os teleportes do Nightcrawler que testei, sozinhos, não.
Limite que fica: o Nightcrawler que voltar por teleporte para o lado do começo com ela já fechada deixa os outros X-Men
sem passagem; a contagem da fuga acaba e a fase recomeça.

### Varredura das fases
"Jogado" = `mdtest` ao acaso com mortes e trocas, 1P e 2P, nos 2 núcleos (8000 a 12000 quadros por semente), mais a
morte do único em campo (`teste_progresso`). Isso vale para **todas** as 23; a coluna diz o que foi além.
"Robô" = `testes/robo.py`: bate, pula e corre até o inimigo; pela RAM repõe a vida dos X-Men, baixa a dos inimigos e mata
todos em campo de tempos em tempos. Quem acaba a fase é o jogo. Ninguém jogou esses trechos à mão.

| Cena | Chefe, portão ou gatilho | Risco | Testado | Resultado |
|---|---|---|---|---|
| 0 Siberia | parede de saída | baixo | jogado | ok; timers corrigidos |
| 2 SentinelsD1 | portas por golpe, saída por segmento | baixo | jogado | ok |
| 4 SentinelsB1 | elevador | alto | morte em cima dele | congelava; corrigido |
| 6 SentinelsA1 | Hologram: trava da arena, 2 elevadores | alto | inteira, até a cena 7, com e sem morte; Nightcrawler para os dois lados, igual à original | câmera parada; corrigido |
| 7 SentinelsB2 | contagem da fuga mata todos | alto | fim forçado | pulava a fase; corrigido |
| 7 | Barrier $0DC816 (4 postos) | médio | as 4, lado trocado, 1P e 2P | fechava com o X-Men do lado do começo; corrigido |
| 9 AvalonB1 | câmera de abertura | baixo | jogado | ok |
| 11 AvalonB2 | BigAcolyte: x > $1A5E, câmera em $1A3C | alto | portão no ar e no chão | fechava no ar; corrigido |
| 13 AvalonA2 | saída por segmento, pisos retráteis | baixo | jogado | ok |
| 15 AvalonA3 | Exodus, fim por vida 0 | baixo | robô até a cena 17, 1P e 2P, com mortes na luta e na saída (vida do chefe baixada) | ok |
| 17 AvalonA4 | Magneto: travas em $1A4/$39F/$600/$750, soltas pelo globo; acaba na ThronePhone | médio | do começo à vitória com mortes, nos 2 núcleos | ok |
| 19 BaniMazaB2 | Tusk: espera os 2 na plataforma | alto | P2 sai com o P1 esperando | esperava para sempre; corrigido |
| 21 BaniMazaA1 | portas quebráveis, bolsão | médio | resgate do bolsão | corrigido |
| 23 BaniMazaA2 | Apocalypse; BeamScooter espera os vivos livres (+$3A) | médio | vencido com mortes (Wide; vida do chefe baixada) | ok |
| 25, 27 | parede de saída | baixo | jogado | ok |
| 29, 31 | PerimeterDoor (11 golpes), enchente | médio | robô quebra a porta e sai para a 31 e a 33, 1P e 2P, com mortes (posto perto da porta pela RAM) | ok |
| 33 SavageA4 | SavageBio corre até o alvo sem limite de tempo | médio | robô até a cena 34 e a 35, 1P e 2P, com mortes na luta e na saída (vida do chefe baixada) | ok |
| 35 SpaceB1 | BigBio | alto | portão e morte na luta | pulava para a 37; corrigido |
| 37 SpaceA1 | fundo do elevador mata todos | alto | fim forçado; robô vence o Deathbird e sai para a 39, 1P e 2P, com mortes | pulava a fase; vencer e morrer na saída recomeçava (v0.10); Deathbird sumia depois do mergulho; corrigidos |
| 39 CloneA1 | parede de saída, chão fora do mapa | médio | resgate | ok |
| 41 CloneA2 | salas com limite de câmera | alto | morte na queda | pendurado; corrigido |
| 43 CloneA5 | BroodBoss, garra, XClones, câmera em (1952, 1432) | alto | robô do BroodBoss à garra, 6 clones, cena 44, créditos (45) e volta ao começo, 1P e 2P, com mortes, inclusive com a arena travada (vida baixada; levado pela RAM até cada clone: **a subida a pé pela torre não foi jogada**) | Nightcrawler preso em cima do teto; corrigido |

- Um savestate da v0.9 já travado não se conserta na ROM nova: o código mudou de lugar. É preciso refazer a fase.

## Save do passo 6 (14/12/2026)

Código em `patch/save.asm` (incluído depois do `troca.asm`; `SEM_SAVE` desliga). Testes `testes/teste_save.py` e
`testes/teste_sorteio.py`. Decisão de design (14/12, durante o passo): **um slot só**, sem menu de abertura.
- **Boot:** volta a ser o do original, direto na Sibéria (o `JogoNovo` não escolhe mais o logo). O `NascerP1` soma à
  semente do `Rand_Seed` um número da SRAM que a cada nascimento do P1 na Sibéria é lido, misturado (xorshift32) e
  gravado de volta (`SementeSram`; o `Rand_Seed` usa só a palavra baixa, por isso a alta é dobrada nela). Vindo do
  título, soma também o VBlank. Medido: 10 boots seguidos com a mesma SRAM deram 6-7 X-Men diferentes nos 2 núcleos a 100% e 4 no Wide a 400%.
- **Gravação:** `SaveTalvez`, chamada pelo `EntradaMod` a cada passada do laço com o mod ligado: a primeira passada
  de cada fase (cena da lista das 23, menos a Sibéria) grava uma vez (`SV_ULTCENA`). Demonstrações ficam de fora pelo
  `ModLigado`; a Sibéria sem botão acaba no logo, nunca na fase seguinte.
  **O bit 1 do `g_ProgressFlags` não serve de "jogo assumido"**: o botão só o liga se o bit 0 já estiver ligado, e o
  bit 0 só liga na cena do logo. No boot direto ele fica 0 o jogo inteiro.
- **CONTINUE:** pausa de 1P na Sibéria com save válido (`PausaSave` no `.pausa1` do `EntradaMod`) abre o
  `MenuContinue` no lugar da pausa do jogo: PAUSE e seta + CONTINUE, só a palavra (na v0.4 havia rosto e número da
  fase; em teste, o jogador leu o número como vidas).
  A, B ou C: tela desligada (`g_VdpReg1` $FFE4B8 sem $40, escrito na VDP), `PoeXMen` para o P1 (se outro X-Men) e o
  P2, e a cena gravada pelo mesmo caminho do fim da demonstração (`g_SceneIndex` = cena, `g_SceneIndexSet` = 1,
  `g_SceneExitTimer` = 1). O pool enche no `FimCena`. A carga da fase religa a tela. START: volta ao jogo
  (`FechaEspaco`). Em 2P a pausa continua a do passo 5 (CONTINUE / REMOVE 2P), sem save.
- O `EntradaMod` não faz nada durante o fade da entrada da fase (`g_PalFadeActive` $FFC7FE): START nos primeiros
  ~30 quadros da Sibéria não pausa (o original também não).
- Magneto liberado é gravado (`R_MAGNETO`), mas a regra do jogo é pela cena (>= 18): carregar a cena basta.

### SRAM ($300000, 16 bits, 64 KiB; header `$1B0` = "RA" $E0 $20, $300000-$30FFFF)
| End. | Tam. | Uso |
|---|---|---|
| 300000 | long | "XM2S" ($584D3253); sem ele, `GaranteSram` zera os 32 bytes do começo |
| 300004 | long | semente do sorteio (xorshift32; 0 vira $2545F491) |
| 300010 | 10 | registro: +0 word $5853, +2 word cena, +4 X-Men P1, +5 X-Men P2 ($FF = 1P), +6 Magneto (0/1), +8 word soma das 4 palavras + $5A5A |

### RAM do mod ($FFFEB4-$FFFEB9)
| End. | Tam. | Uso |
|---|---|---|
| FFFEB4 | word | última cena gravada ($FFFF no jogo novo) |
| FFFEB6 | byte | 1 = menu CONTINUE aberto (testes) |
| FFFEB7 | byte | 1 = o CONTINUE carregou (testes) |
| FFFEB8 | word | gravações desde o boot (testes) |

VRAM do menu: CONTINUE $7BC-$7C3 e seta $7C4 (área livre de toda fase). `ArteDigitos` (0-9 da fonte da seleção)
continua no `rostos.inc` (`gerar_rostos.py`), sem uso desde que o número saiu do menu.

## Movimento do passo 7 (14/12/2026)

Código em `patch/movimento.asm` (incluído no fim do `main.asm`; `SEM_MOVIMENTO` monta sem ele, cada `MOV_*` = 0
desliga uma mecânica). Teste `testes/teste_movimento.py` (6 e 3 botões, núcleo normal e Wide, e a original no
modo `orig`, que confere que ela NÃO faz nada disso).

**Como o jogo se move** (xmen2disasm, conferido no `mdtest`):
- `XPlayer_Update` ($1F1644; o Wolverine passa pelo dele, $197A3C, que chama este) move, conta os relógios e chama
  o estado `+$5C` quando a espera `+$6C` < 1. `XPlayer_StateControl` ($1F0A94, vtable +$A6) é o centro: lê o
  controle e despacha (B ataque, C pulo, A especial, direção anda).
- Controle por jogador (`+$9D` 0/1; P2 = endereço - 2): `g_Pad1Held` $FFC7CA, `Pressed` $FFC7DA (borda),
  `Released` $FFC7D6, **`Latch` $FFC7D2** (apertado e ainda seguro; o jogo limpa o bit ao usar: o pulo do chão e o
  ataque leem o latch). Máscaras fixas (`Game_InitButtonMasks`): C $20, B $10, A $40, Y $200, Z $100.
- `+4` $1000 no ar; `+$90`: 8 pulou (o `DropThrough` também liga), 4 pulo duplo usado, $200 pouso processado
  (`XPlayer_Land` liga, `LeaveGround` desliga), $200000 ataque agachado. `+$2E` bit 4 virado à esquerda.
- Andar: `XPlayer_WalkAccel` põe `+$1E` = registro +$1E (80 em todos) e `+$22` = registro +$1C; no chão a
  velocidade `+$16` anda ao longo do segmento (`+$72`). Parar é na hora (`XPlayer_Stand`); virar era frear 80 por
  quadro (13 quadros de 900 a -900). No ar `XPlayer_AirSteer` ($1F241C) usa registro +$12/+$14 (Beast, Cyclops,
  Gambit e Wolverine com aceleração = máximo; Nightcrawler 128, Psylocke 128, Magneto 200) e freia $40/quadro sem
  direção ($1F24A2/$1F24C0, `moveq`).
- **O pulo variável já existia**: `AirSteer` usa a gravidade +$C (solto, 350-400) em vez de +$E enquanto C está solto
  e vy < -900. Toque de 1 quadro: Beast 36 px (segurado 124), Magneto só 74 (206): a gravidade solta dele é 80.
- **Aterrissagem forte**: pouso com queda > 1099 (`+$1C`) vai a `XPlayer_StateHardLanding` ($1F31F0; Cyclops $1E3278 e
  Gambit $1D04C4 passam por ele), que só sai com o tempo (registro +$23) ou com um aperto (`XPlayer_ActionPressed`
  lê o **Pressed**, não o latch). O Beast cai nela em todo pulo cheio.
- **Invencibilidade é `+$6A`** > 0: `XPlayer_TakeDamage` ignora o golpe, `Obj_CollideSegs` pula o gancho de bloqueio;
  o jogo desconta 1 por quadro sozinho. Piscar é outro bit (`+6` $40, ligado só na dor). O dash usa `+$6A` sem piscar.
- Ataque no chão (`XPlayer_GroundAttack` $1F2F0C) zera vx e põe `XPlayer_StateAttackCombo` ($1F2E56; fim em
  `XPlayer_AttackRecover` $1F2B8E, que devolve a direção segura ao latch). Cada classe tem os seus estados de ataque
  (Magneto $1CE34E.., Gambit $1D059C.., Psylocke $1B9198..): o mod não os lista; marca "ataque" quando B estava no
  latch num estado livre e o estado deixou de ser livre.
- Passo duplo do 2P (`g_TwoPlayerStep`): `Pad_Update` roda uma vez por passada, então um aperto de 1 VBlank pode se
  perder. Os relógios do mod descontam 2 nesse modo.

**Gancho e dados** (todos com a mecânica desligada voltam ao original):
| Onde | O quê |
|---|---|
| $1F173A (12 bytes, XPlayer_Update) | `Movimento` ($204FF4 no build de 14/12): refaz `tst +$6A / andi +6`, roda antes do estado, fora das demonstrações (`g_DemoActive` $FFC7E6, `g_SndMute` $FFE954) |
| `EstadoDash` ($205430) | estado novo do dash no `+$5C`; ao fim devolve `StateControl` |
| registro +$1E dos 7 (Beast $182A16, Cyclops $1E2A52, Gambit $1CEE64, Nightcrawler $1A6180, Psylocke $1B9002, Wolverine $1964F4, Magneto $1CD99C) | aceleração do andar 80 -> `ACEL_ANDAR` 300 |
| registro +$14 de Nightcrawler, Psylocke, Magneto | aceleração no ar = +$12 (668, 578, 650) |
| $1F24A2, $1F24C0 (`moveq #$40,d1`) | freio no ar sem direção `AR_FREIO` $7F |

Estados livres (`TabLivre` + vtable +$A6): `XPlayer_Walk` $1F3342 / `StateWalk` $1F33D0, `Stand` $1F39C4 /
`StateStand` $1F383A, `Crouch` $1F37F2 / `StateCrouch` $1F364E / `StateCrouchLook` $1F35DC, `StateLookUp` $1F09D6,
`StateDoubleJump` $1F2972. Agachar das classes que têm o seu (Beast, Psylocke, Wolverine) não entra: dali não sai dash.

**Mecânicas:**
- Coyote: no chão num estado livre o contador fica em `MOV_COYOTE` (6); no ar, sem o bit 8 e livre, C apertado chama o
  pulo da classe (vtable +$82) e limpa o C de Pressed e Latch (senão vira pulo duplo no mesmo quadro).
- Buffer: C apertado no ar arma `MOV_BUFFER` (8) quadros; se o pulo duplo aconteceu (bit 4 mudou) desarma. No chão,
  com o pouso processado (+$90 $200) e estado livre ou aterrissagem forte, liga C em Pressed e Latch.
- Corte: borda de soltar C, no ar, bit 8, vy < 0, livre ou atacando: vy *= `PULO_CORTE`/256 ($60). Magneto com A
  seguro (voo do passo 3) fica de fora.
- Dash: Y (raw `$FFFA58`/+2 com $4000 = 6 botões) ou toque duplo (3 botões: aperto na mesma direção até
  `TOQUE_JANELA` 12 quadros depois do anterior). Direção: a segura, senão para onde olha. Liga `+$6A` = 14,
  `+$5C` = `EstadoDash`, que mantém vx = ±`DASH_VEL` ($600), `+$22` = $600, `+$1E` = 0 e, se começou no ar, vy e
  gravidade 0, com a animação de correr (`XPlayer_SetWalkAnim`). No fim: vx de andar (ou do ar e gravidade normal),
  recarga `DASH_RECARGA` 30, direção segura no latch. Estado trocado por fora (troca de X-Men, roteiro): o contador zera.
- Esquiva (Y, `DASH_Y_TRAS` 1, pedido em teste em 14/12 depois da v0.5): para trás de onde olha, sem virar
  (`MV_DDIR` bit 1), ~66 px, com o último quadro do pulo (descendo) fixo e vx 0 no fim. Quadro do sprite = `+$2F`
  (`+$38` = o anterior); `Actor_SetFrame` $15E410 grava `+$2F` e, se mudou, limpa `+$2E` bit 5 e liga `+4` bit 3.
  Medido pulando (+$2F no ar): Beast $0E, Cyclops $13, Gambit $1E (depois $20/$21 na queda longa), Nightcrawler $22,
  Psylocke $14, Wolverine $34, Magneto $2B; pouso duro: Beast $03, Cyclops $1F, Gambit $17, NC $12, Psylocke $09,
  Wolverine $10, Magneto $2E. Tabela `TabEsquiva` por registro (+$8C). No ar o jogo deixa `+$44` = 0 (sem script).
- **Bugs da v0.5 no aparelho de teste (14/12, por savestate):**
  - Wolverine preso na Sibéria (x 4420, y 787): `+5C` = StateControl, `+4` $1000 (no ar) e **`+6` $2000** ligado.
    `+6` $2000 = escalando: ligado por `Wolverine_StartWallClimb` $196E64 e `Wolverine_StateGrab` $197116 (Nightcrawler:
    $1A6B4C, $1A70C6, $1A7112), desligado pelos estados de escalada ($1968F0, $196AA2, $196FCA; NC $1A669E...). Num
    estado livre com ele ligado o jogador afunda 19 px no piso e nunca pousa (limpar o bit à mão solta). Caminho
    do mod: um B no quadro da agarrada marcava "ataque" e a direção segura (12 quadros) "cancelava" para
    StateControl sem desligar o bit (reproduzido na v0.5 pelo `caso_escalada`). Correção: escalando não há ataque
    marcado, marca de ataque vence em `ATQ_MAX` 60 quadros, e estado livre com $2000 o desliga.
    `+$BC` = objeto agarrado, `+$C0` & 3 = tipo (1 teto, 2/3 parede; 0 fica parado no `StateGrab`).
  - Pulo baixo: com C seguro até o fim a altura era a mesma da v0.4, mas o corte valia em qualquer ponto da
    subida; aperto normal de 8-20 quadros perdia 10-30% (Beast 12 quadros: 89 contra 95). Agora só corta se C
    soltou nos primeiros `CORTE_JANELA` 8 quadros de subida ((vy - registro+$10) / registro+$E).
  - RetroArch: `.state` = RZIP v2 (zstd) com bloco `MEM ` do RASTATE; `testes/estado_retroarch.py` decodifica; `load_state` do mdtest carrega na ROM exata
    (e, no caso, também no build novo).
- **Pulo duplo livre** (`MOV_DUPLO_LIVRE`, pedido em teste depois da v0.7): `XPlayer_CanDoubleJump` $1F293A
  aceita se `+$90` bit 4 (usado) zerado e registro+$4E < vy < registro+$50. Só Nightcrawler (-1536..0; vtable +$92
  = $1F293A), Psylocke e Wolverine (-1024..768) têm; os outros usam $1F01F4 (não) e janela 0..0. O mod grava
  -$8000/$7FFF em +$4E/+$50 dos três registros ($1A61CE, $1B9050, $196542): pulo duplo do começo do pulo até o
  chão, caindo da beirada sem pular e depois do dash. O impulso é o do registro (+$52: NC 488, Psylocke 1106,
  Wolverine 768; o Wolverine sobe ~16 px). O bit 4 não acende no aperto (o estado `StateDoubleJump` $1F2972
  impede outro): o teste mede o salto de vy.
- Cancelar: ataque marcado + C no latch (chão, depois de `ATQ_PULO_MIN` 4 quadros), direção segura (chão, depois de
  `ATQ_ANDAR_MIN` 12; a direção volta ao latch, como o `AttackRecover`) ou C apertado no ar com pulo duplo disponível
  (vtable +$92) -> `+$5C` = StateControl, `+$6C` = 0, limpa $200000. Dor (+6 $40) ou morte desmarcam. O dash também
  sai de um ataque.
- Virada: no chão em `StateWalk` com a direção contrária à velocidade, vx = 0.

### RAM do mod ($FFFEC0-$FFFEE3)
| End. | Tam. | Uso |
|---|---|---|
| FFFEC0 / FFFED0 | $10 | bloco do P1 / P2: +0 coyote, +1 buffer, +2 bit do pulo duplo no aperto, +3 dash (quadros), +4 recarga, +5 direção do dash, +6/+7 último toque e quadros desde ele, +8/+9 ataque marcado e quadros, +$A ataque pendente, +$B dash no ar, +$C cancelamentos, +$D pulos de coyote, +$E word dashes (os 3 últimos são para os testes) |
| FFFEE0 | word | $4D56 = blocos zerados desde o boot (a RAM não começa em zero) |
| FFFEE2 | word | pulos de buffer (testes) |
| FFFEE4 | word | troca.asm: `XP_PULADAS`, cenas de seleção vazias puladas (testes) |
| FFFEE6 | byte | troca.asm: `XP_DEMO`, 1 = demonstração rodando. Livre: $FFFEE7-$FFFEFF |
Os blocos (menos os contadores de teste) zeram quando o contador da fase ($FFC7DC) está em 0-2: nada de uma fase
passa para a outra.

**Medido** (`teste_movimento`, Beast na SavageC1, original -> mod): velocidade máxima de andar em 13 -> 5 quadros;
virar de +900 a negativo em 13 -> 2; coyote: C 2 quadros depois de sair da beirada sobe 112 px (original cai), 12
quadros depois não pula; buffer: C 4 quadros antes do pouso pula ao pousar (original não), 16 antes não; toque de
C: Beast 36 -> 24 px, Magneto 74 -> 16 (segurados iguais, 124 e 206); dash 78 px em 16 quadros, `+$6A` de 13 a 2,
no ar reto (y ±1), recarga de 30 quadros; não atravessa a parede de SentinelsD1 (Gambit encostado em 908 fica em
908, chão e ar); B + C: no ar no mesmo quadro (original 9 quadros depois); B + direção: anda 16 quadros depois do B
(original ~29). Iguais nos 2 núcleos e nos pads de 3 e 6 botões; dash do P2 pelo controle 2.

## Tela de título do passo 8 (14/12/2026)

Achado lendo `Cerebro_PlayIntro` ($65E6C, cena 48 LogoAndDemo) na disasm e conferido na VRAM pelo `mdtest`
(planos, tabela de sprites em $F000), original no quadro ~1440 depois do início da cena 48.
- **"CLONE WARS"** é sprite: o quadro 1 de `Art_CerebroSpr` ($618DE, definição tipo $18; jt[440] = `$DE2(a5)`,
  cujo `jmp` está na ROM em $FE2, ponteiro em $FE4). O jogo desenha o quadro num bitmap (`Spr_RenderToBitmap`) e o
  amplia por software (`Cerebro_BigSpriteInit/Decode/Draw`): de x $A0 até x $48 ($664EE), depois sobe de y $95 a
  $8F (x de $666D0 a $666C4). Na tela: 5 sprites 4x2, tiles $5DC.., paleta 2, x 72..231, y 143. Reserva de tiles
  $2C ($664A0 `move.w #$2C,-$1E0(a6)` e $664B2 `addi.w #$2C,g_VramTileCursor`). Quadro 0 da mesma definição é o
  logo X-MEN. Peças de 8 bytes {x, y, attr (nibble alto = tiles-1, baixo = tamanho), deslocamento dos tiles}.
- Fonte do CLONE WARS (14 px por letra, 13 linhas úteis em 16): só C L O N E W A R S. O passo 8 montou P (o A sem
  a perna direita) e U (topo das hastes do L, lados e fundo do O).
- **"DEVELOPED BY  HEADGAMES, INC."** é texto no plano A: `Cerebro_PrintText` na linha 21 (TextWinBottom-1),
  coluna TextWinLeft+1 = 6; janela de texto nas colunas 5..34. Fonte ASCII $20-$5F em tile $6C0 + (c - $20),
  paleta 3, prioridade (só maiúsculas; tem hífen e algarismos). String `Str_DevelopedByHeadgamesInc` em $66B04
  (30 bytes). "PRESS START" usa outra fonte, de sprite, em $640 + (c - $20).
- **Mod** (`patch/titulo.asm`, `SEM_TITULO` desliga): `patch/gerar_titulo.py` gera `titulo_plus.inc` (cópia da
  definição, 5868 bytes, com o quadro 1 de 240 px: as 8 peças antigas 38 px para a esquerda + 2 peças 4x2 do
  " PLUS", +16 tiles; caixa (-120,-18,120,-2)); o ponteiro em $FE4 aponta para ela; reserva $2C -> $40 tiles (VRAM
  $5DC..$61B, livre no título: o resto do título está abaixo de $5DC ou a partir de $640); x final $48 -> $28 nos
  três lugares. Os remendos trocam só opcode e imediato (4 bytes) e deixam o deslocamento original: o aviso de
  "meio de instrução" do `mdpatch` é esperado. A linha fica em x 40..279: centrada e dentro da 4:3 no Wide, nada nas
  faixas. O crédito "MOD BY STEVEMAUCARATER - 2026" tem 29 letras, como o original: entra no lugar, colunas 6..34,
  4 px à direita do centro exato (como o original).
- Teste `teste_titulo.py`: original x mod num processo cada, núcleos normal e Wide; linha 21, linha ampliada pixel
  a pixel (= quadro 1 da definição para onde $FE4 aponta, e os primeiros 160 px = CLONE WARS do original), x 40..279,
  planos A e B (colunas 0..39) e demais sprites iguais ao original.

## Material de terceiros (só mapa; refazemos tudo no `main.asm`)

### crabsmack/xmen2disasm e xmen2-pc (GitHub, clonados em `ref/`)

- Licença **MIT** nos dois (copyright 2026 crabsmack). O motor do port (segagenesisrecomp) é PolyForm
  Noncommercial, mas não usamos nada dele. MIT permite copiar com o aviso de copyright; mesmo assim só
  usamos nomes, endereços e explicações como mapa. Crédito no README/abertura.
- Serve de mapa: nomes das 3621 funções (importados no Ghidra deste projeto com `mdghidra funcao`, via
  `ghidra_lote.txt`), `src/ram.asm` (546 globais, convertidas para endereço absoluto), `docs/NOTES.md`
  (subsistemas, registro do personagem, slots das classes, câmera, streaming, pausa e trapaças).
- O port documenta para o widescreen 16:9 (400 px) a lista de **todos os pontos de largura** do jogo
  (cortes de desenho, janelas de ativação/nascimento, limites de câmera, streamer do mapa, HUD, sprites
  que dão a volta nos 9 bits do X) e o 2P a 60 (só `g_TwoPlayerStep = 0`). Trechos em
  `ref/xmen2-pc/docs/NOTES.md` seções E3 e E5. Mapa direto para os passos 1 e 4.
- O roteiro cita "bug do chefe Magneto com widescreen" e "animação de espera do Gambit não usada": no port,
  o idle do Gambit é sorteado por `GAMBIT_IDLE_CHANCE $ED5` (NOTES, P34_SelectIdle). Procurar lá no passo 3.

### IPS do BillyTime! Games (em `ref/ips/`, nada executado)

Baixados: RHDN 5684 "X-Men 2 SRAM" v1.1b (`X-Men 2 - Clone Wars SRAM.ips`), RHDN 8110 "SRAM - Wall
Warp" (69 bytes, por cima do SRAM) e Romhack Plaza "Ultimate X-Men 2" v2.0 (`Ultimate X-Men 2 v2.ips`,
aplica direto na original e já inclui o SRAM). O RHDN 10052 (BlodTor) não tem download direto na página.

**SRAM (5684)**, também dentro do Ultimate:
- Header: nome "X-MEN 2 SRAM", `$1A0` fim da ROM $27FFFF, `$1B0` "RA" $F820 SRAM $200001-$200200 (bytes
  ímpares). A ROM vai a 2,5 MiB ($200000-$27FFFF quase toda zero; o código novo fica em $1FFEF0-$1FFFCF,
  que é $FF livre no fim da original, e em $2092xx-$2094xx).
- `$005DDE` (`addq #1,CENA` em Game_SceneLoop) -> `jmp $1FFEF0`: grava a cena (`movep.w` em $200001,
  liga a SRAM com `$A130F1 = 1` e desliga) a cada fase nova.
- `$15C6AC` `beq` -> `nop` e `$15C700` -> `jmp $1FFF20` (em Pause_HandleInput): libera a combinação C+Direita
  na pausa para carregar (lê a cena da SRAM, `CENA = gravada - 1`, sai da pausa) e Esquerda+C para voltar à
  seleção. Sem save gravado, tela preta.

**Wall Warp (8110)**: `$1F8BAC` (Obj_CollideSegs) -> `jmp $1FFF60`: se `$FFEB38` (P1 +$90) = $A0
(flags do teletransporte do Nightcrawler), devolve "sem contato" e o teleporte atravessa paredes. Só P1.

**Ultimate X-Men 2 v2.0**, além do SRAM e do Wall Warp:

| Faixa | Original -> Ultimate | O que faz |
|---|---|---|
| $05CFA5 | $1E -> $0F | Tusk_Init: vida 30 -> 15 (Tusk com metade) |
| $0DCFA3 | $3C -> $FF | Blast_StateStick: 60 -> 255 quadros ("portas elétricas abertas por mais tempo"; conferir no passo 2 que é a porta) |
| $1179AD | 3 -> 4 | XPowerPlusPowerUp (DNA grande): +3 -> +4 barras |
| $117AD6 | `move.w #$900,$68(a4)` -> `jmp $209300` | MondoPlus (DNA de vida cheia): vida $900 e `addq #1,g_P1Lives` (+1 vida, sempre no P1 mesmo se o P2 pegou) |
| $182A16-$182A1D | 04 04 04 04 04 08 08 08 -> 08 08 08 08 08 0F 0F 0F | registro do Beast: força dos ataques dobrada |
| $1B9006 | 2 -> 3 | registro da Psylocke +4: espada mais forte |
| $1B9011 | $51 -> $40 | Psylocke +$E gravidade menor: pula mais alto |
| $1CD9AB | $23 -> $15 | Magneto: gravidade menor |
| $1CEE73 | $46 -> $41 | Gambit: gravidade menor |
| $197A6C | 3 -> 7 | Wolverine_Update: regenera até 7 barras (o roteiro pede manter 3 e acelerar: mudar `$197A64` $384 -> $E1) |
| $1F2175 | 1 -> 2 | XPlayer_UpdateCharge: carga 2x (vale para todos que usam o medidor) |
| $1F01F5, $1F2969, $1F2B62 | CanDoubleJumpNo -> `jmp $209200`; CanDoubleJump 0 -> 1; DoubleJump -> `jmp $1FFFA0` | voo do Magneto: o pulo duplo do Magneto (classe low word $379A em $FFEAAA) vira impulso fixo vy = $F900 |
| $1CDB8E, $1CDBAC | Magneto_AirSteer -> `jmp $2094A2` / `$209400` | voo em 8 direções enquanto liga com A no ar (flag em `$FFD030`), C trava no lugar; velocidades $280 / $220 |

Observação: o código do Ultimate em $2092xx-$2094xx fica no espaço onde a SRAM é mapeada ($200000+);
funciona porque a SRAM só é ligada durante a gravação. No nosso mod (passo 6) o save vai em $300000 se a
ROM passar de 2 MiB (lição do Urban Strike) ou o código novo fica abaixo de $200000.

## Quedas de quadros relatadas (15/12/2026, só medição, v0.14)

Pergunta: em teste apareceu queda em cena cheia, e os testes medem 60/s. **O laço do jogo não é a causa**; o resto fica entre
o emulador e a tela, ainda sem medição no aparelho.

- **Passeio pelos pontos de nascimento** (`passeio.py`: até 10 por fase + o começo, 8 s de briga em cada, ~95 mil VBlanks;
  a 200/300% até 8 por fase, 6 s). VBlanks sem passada do laço, no Wide:

  | CPU | mod 1P | mod 2P | original 1P |
  |---|---|---|---|
  | 100% | 10,1% (4:3: 3,8%) | 44,9% | 1,2% (4:3) |
  | 200% | 0,08% | 0,48% | - |
  | 300% | 0,06% | 0,38% | - |
  | 400% | 0,05% | 0,06% | 0,07% (4:3) |
  | 500% | 0,06% | 0,19% | 0,05% |

  Original 2P = 50% sempre (30/s de projeto). Nas 4 fases abertas a 500% (PC e pilha em cada perda, `passeio_c.py`) nenhuma
  perda é de combate: são o fade do teleporter na CloneA2 (`Pal_FadeOutWait`/`Pal_FadeInWait`) e o redesenho do mapa
  (`Cam_SetPos` -> `Map_StreamRows`) depois do teletransporte do teste.
- **2P cai a 30/s por 3 s** quando esse redesenho estoura duas passadas (`PassoFim`, `SEGURA_PASSO` 90), mesmo a 500%: visto em
  2 de 202 pontos, sempre depois do teletransporte do teste. Não vi acontecer em jogo normal.
- **Sprites**: a 400/500% quase nunca passam de 25 por linha nem enchem a tabela de 80 (0% dos quadros, arredondado).
- **Peso do mod a 100%** (trace no MAME, CloneA1, 100 quadros): 8783 instruções por quadro contra 8166; ~820 são do mod
  (câmera ~250). As mais caras são do jogo: `LightBeam_Draw` 732, `Level_FrameLoop` 628, `Scroll_ComputeParallax` 489.
  AvalonA2 no Wide a 100% fica a 30/s (suspeita: `EspelhoFaixas`, não isolado).
- **Custo para o emulador** (PC, ms por quadro em briga): 1,02 a 200%, 1,20 a 300%, 1,41 a 500%. A diferença é a espera ativa do
  `NovoWaitVBlank`. **Protótipo com `STOP`** (`faz_stop.py`, numa cópia): 0,91 a 500% (-35%), RAM e tela iguais às da v0.14 nas
  23 fases, 1P e 2P, a 400 e 500%; a 100% a RAM difere em 5 fases (1P) e 8 (2P), não investigado.
  **Armadilha**: com overclock o núcleo executa algumas instruções depois do `STOP`; se uma delas mascara a interrupção, a CPU
  dorme para sempre (travou no boot a 500%). Com 12 `nop` depois do `STOP`, não travou.

## Espera do VBlank dormindo (15/12/2026, checksum `$F871`, base `$6084`)

Só `NovoWaitVBlank` mudou (`main.asm`, `DORME`). Antes, a CPU lia o status da VDP em laço até o VBlank, e o emulador
interpretava cada volta. Agora ela dorme com `STOP #$2000` até a V-int.

- **Quando dorme**: gancho da V-int = `VDP_FrameUpdate`, V-int ligada no registrador 1, máscara 0 (a do jogo, medida) e
  fora do VBlank. Nos outros casos, a espera antiga. Acordou sem o trabalho da V-int feito: confere tudo de novo.
- **Ganho a 500%** (`teste_espera.py`, ms por quadro neste PC, contra a mesma fonte com `-D DORME=0`): núcleo normal 0,85 contra
  1,43 (-41%); Wide 0,88 contra 1,35 (-35%). Em todas as rodadas, com o PC livre ou ocupado: 37-44% e 29-36%. O tempo absoluto no aparelho de teste não foi medido.
- **Igualdade**: 23 fases, 1P e 2P, dois núcleos, 400 e 500%: RAM (menos a pilha), VRAM e tela idênticas, 184 de 184. Contra a
  `$6084`, no Wide: telas e RAM $FFC900-$FFE8FF iguais, 92 de 92. A 100% a hora da V-int muda e a lógica diverge; o
  ritmo fica igual (833 passadas em 1000 VBlanks contra 834; Wide 777 contra 775).
- **A pilha desce até $FFAF27** no carregamento (descompactador Nemesis) e deixa restos de interrupção lá.
- **Armadilha do Genesis Plus GX**: com overclock ele executa algumas instruções depois do `STOP`, porque a conta de ciclos do
  opcode supõe 100%. Se uma delas mascarar a V-int, a CPU não acorda mais: foi o travamento do protótipo. Aqui a
  seguinte abre a máscara; nem com 0 `nop` travou (300 e 500%), e os 16 são margem.
- **Robustez** (`teste_dorme.py`, 100/200/400/500%, dois núcleos, com e sem Frameskip): boots, resets, título, demos, todas as
  fases fora de ordem, pausa, fileira, 2P e savestate em qualquer quadro, 72 processos por CPU Speed sem dormir
  para sempre. Uma ROM com o defeito de propósito falha nos 12 de 12. `teste_sonda.py` com 40 boots: tudo certo.
  MAME: 9000 quadros sem controle e 4000 com troca de fase, sem travar.
- **2P, 3 s de passo duplo depois de um engasgo: ficou como estava.** Em 10 fases, 1 min de 2P em cada a 500%, nunca entrou. A
  correção testada (0,5 s na primeira vez, 3 s na reincidência) piorava um pouco o ritmo a 100% no núcleo normal: média 59,53
  contra 59,61, mínimo 58,63 contra 59,07.

### CloneA5 em 2P: tela parada ao entrar (corrigido em 15/12/2026, build $70AB; era da v0.14 e da v0.15)
Entrar na cena 43 com dois jogadores parava o jogo ~2600-3830 quadros (43-64 s) a 100% e ~500-730 (8-12 s) a 500%.
- **O lixo é do jogo original:** em 2P `CloneA5_InitCamera` chama `CloneA5_CamApply` antes de o `BroodBoss_Init` ($0866CE) dar
  valor a `g_SceneVar3B24`/`3B22` ($FFC6DC/$FFC6DE, x/y da arena). Ali sobra o que a cena anterior deixou: ponteiro do
  cursor da seleção ($FF6A94 no original -> y = 27284; $FF6B94 no mod -> 27540). No original a entrada sai rápida
  porque o `Map_StreamRows` limita o desenho a `g_FgMapExtraH` (1536). A anotação antiga de que só o mod começava assim estava errada.
- **O defeito era do mod:** `SaltoStream` (`wide.asm`) trazia `g_FgStreamY` para 384 px da rolagem, ou seja, 27152, fora do
  mapa. O limite `g_FgMapExtraH - y` ficava negativo e o `dbra` dava a volta: ~62 mil linhas, com y passando 7 vezes por 65535 até parar em 1536.
- **Correção:** `SaltoStream` prende a rolagem a 0..mapa - 320 (x) e 0..mapa - 224 (y) antes da conta. Dentro do mapa a conta é a
  mesma: a 400/500%, RAM $FFC900-$FFE8FF e tela iguais às da $F871 nas 23 fases, 1P e 2P (Wide, 1200 quadros cada).
- **Depois:** VBlank parado 2-4 quadros a 100% e 0 a 500% (original 16-17 e 2), nos dois núcleos, vindo da 41, pelo CONTINUE e
  em ordens ao acaso. A câmera ainda passa alguns quadros no lixo até o chefe nascer, como no original, com a tela apagada.
- **Outras cenas:** nas 23, em 1P e 2P, só a 43 abre com a câmera fora do mapa por lixo. A AvalonB1 (9) passa 2 quadros em
  y = 1072, no original também, sem parar. Maior parada: 26 quadros a 100% (original: 46, na SpaceB1).
- Teste: `teste_carga.py` (falha na $F871 em `continua`, `ordem 1` e `lixo`). `PARADO` do `teste_dorme.py` voltou a 400.

## Espaço livre na ROM

- `$1FFED2-$1FFFFF` é $FF depois do driver de som (o BillyTime usa $1FFEF0-$1FFFCF). Pouco. O `mdpatch`
  expande a ROM por padrão; a 2 MiB+ o save tem de ir a $300000.

## Ghidra

`ghidra/`: importado, semeado com `cob.txt` (13 execuções do MAME + 3621 entradas da disasm; 4154
funções, 14 PCs fora de função) e com os nomes da disasm (`ghidra_lote.txt`: `funcao` para cada uma,
`renomear` para ~45 globais; 12 entradas não viraram função). `patch/simbolos.inc` tem 3659 nomes.
O descompilador não sabe que A5 = $200 (mostra `unaff_A5`): ler `-d(a5)` pela regra acima ou pelo
`src/f/<ADDR>.asm` da disasm, que já vem comentado.

## Testes (`testes/`)

`xm2.py` (endereços e atalhos: `entrar`, `ir_para_cena`, `esperar_fase`, `Laço`; passo 5: `troca_ligada`,
`escolher` (troca pela fileira), `passar_ate` (passa a Cerebro apertando B)), `teste_1p.py`,
`teste_2p.py`, `teste_fases.py` (23 fases por RAM + seleção + Magneto), `teste_velocidade.py` (23 fases
1P/2P a 100/400/500% + ciclo sem controle; `MD_OC=400` roda só um; a 400%+ falha com mais de 3 s seguidos
abaixo de 50 passadas/s), `medir_fases.py` (ritmo por fase), `teste_ritmo_2p.py` (2P a 60 com o ritmo de jogo
do 1P), `teste_overclock_tela.py` (mesma RAM e tela a 300/400/500% nos dois núcleos; pega a corrida do VBlank),
`teste_ajustes.py` e `teste_clone.py` (passo 2: medem original e mod, original num segundo processo),
`teste_poderes.py` (passo 3, idem), `teste_wide.py` (passo 4: detecção, 23 fases e chefes no núcleo Wide,
câmera, espelho das faixas pela VRAM (`espelho_*`) e framerate do título (`titulo_fps`); `WIDE_CASOS=fase_2,chefe` roda só esses, `WIDE_NORMAL=1 ... --caso` mede no núcleo normal),
`teste_troca.py` (passo 5: 6 botões, 3 botões e Wide; v0.14: `regras`, `elevador`, `queda`, `agarrado`, `dois`, `regras3`; v0.18: `buffer` (6 botões) e `buffer3` (3 botões); nos 2 núcleos; cada modo num processo), `teste_sorteio.py` (sorteio da
Sibéria: 10 boots seguidos com a mesma SRAM, cada um num processo, nos dois núcleos), `teste_save.py` (passo 6:
gravar, recarregar e continuar, jogo novo por cima; 6 botões, 3 botões e Wide), `teste_movimento.py` (passo 7:
coyote, buffer, corte do pulo, dash, cancelar ataque, aceleração; 6 e 3 botões nos 2 núcleos e a original),
`teste_titulo.py` (passo 8: CLONE WARS PLUS e crédito, original x mod nos 2 núcleos), `teste_entre_fases.py`
(23 passagens de fase: sem quadro da cena de seleção vazia, telas com texto aparecem, X-Men, pool e save
certos, mod ligado no 1º passo do laço de cada fase; 1P e 2P nos 2 núcleos; e as 4 demos do boot sem o mod,
inclusive pulada com START).
`teste_carga.py` (entrada das fases sem tela parada: em ordem, ao acaso, pelo CONTINUE e com lixo na câmera; `--medir`, `CARGA_LOTES`, `CARGA_CASOS`),
`teste_prioridade.py` (quem entra em campo não vai para trás do cenário),
`teste_sonda.py` (detecção do núcleo Wide: ligar e resetar, com e sem Frameskip, nos 2 núcleos; `SONDA_N`, `SONDA_LOTES` aumentam as tentativas), `teste_progresso.py` (nada tranca o progresso: 36 casos nos 2 núcleos, 21 deles falham na v0.9 e 5 na v0.10; o robô fica em `robo.py`; ver "Portões e
trancas").
Ferramentas: `caca_overclock.py` (estado a 100% + entrada pela passada, compara RAM/tela/VRAM/CRAM entre CPU
Speeds; `tudo` varre as 23 fases), `cenas_overclock.py` (duração das cenas fora da fase por CPU Speed).

## Diário
- 2026-12-18: buffer da troca para a v0.18, build $6CB2 (seção "Buffer da troca").
- 2026-12-16: $92C6 (base v0.16): quem entra em campo fica na mesma profundidade de quem estava ("Profundidade de quem entra").
- 2026-12-16: v0.16 ($70AB): a CloneA5 em 2P não para mais a tela (seção "CloneA5 em 2P").
- 2026-12-15: v0.15 ($F871): voo do Magneto no segundo C e bola até a borda, vista larga ligando sempre, espera do VBlank com `STOP`.
- 2026-12-15: sonda do núcleo Wide corrigida (Frameskip e reset), `teste_sonda.py`; build $6084 (seção "Vista larga não ligou no aparelho de teste").
- 2026-12-15: v0.14, troca com 0,5 s parado no lugar dos 3 s e fileira do 2P embaixo (seção "Quando a troca libera").
- 2026-12-15: fim da varredura (para a v0.11): sentido fixo das barreiras da SentinelsB2, critério do `FaseFalhou`, Exodus,
  Deathbird que sumia no mergulho, X-Men que entrava fora do mapa depois de Cyclops/Gambit, SavageBio, portas da SavageA2/A3 e fim do jogo levados até a fase seguinte (`testes/robo.py`).
- 2026-12-15: bug da v0.9 (preso no chefe da Sentinela) e varredura das 23 fases: seção "Portões e trancas",
  `patch/portoes.asm`, `bolsoes.inc`, `gera_bolsoes.py`, teste `teste_progresso.py`.
- 2026-12-15: sinal de demonstração próprio (`XP_DEMO`, seção "Sinal de demonstração"): o mod deixa de ficar
  desligado nos ~8 s da abertura da AvalonB1; `teste_entre_fases` confere as 23 fases e as demos.
- 2026-12-14: polimento depois da v0.7. Cenas de seleção vazias entre fases não rodam mais (`PulaSelecao`,
  `PulaClone`; seção "Cenas entre fases"), teste `teste_entre_fases.py`; bateria (16 testes) a 100% e `MD_OC=400`.
- 2026-12-14: passo 8. Tela de título: CLONE WARS PLUS e crédito do mod (seção "Tela de título do passo 8"),
  `patch/titulo.asm`, `gerar_titulo.py`, teste `teste_titulo.py`; bateria inteira passa a 100% e `MD_OC=400`.
- 2026-12-14: passo 7. Movimento estilo Dead Cells (seção "Movimento do passo 7"), `patch/movimento.asm`, teste
  `teste_movimento`.
- 2026-12-14: passo 6. Boot direto na Sibéria com semente na SRAM, save de um slot e CONTINUE na pausa da Sibéria
  (seção "Save do passo 6"), `patch/save.asm`, testes `teste_save` e `teste_sorteio` novo.
- 2026-12-14: passo 5. Troca dinâmica, pool e sem vidas (seção "Troca dinâmica do passo 5"), causa do
  "sempre Gambit", `patch/troca.asm`, `gerar_rostos.py`, testes `teste_troca` e `teste_sorteio`.
- 2026-12-14: passo 4. Vista larga e câmera (seção "Vista larga e câmera do passo 4"), `patch/wide.asm` e
  `gerar_wide.py`, teste `teste_wide`, `--wide` no `medir_fases`/`teste_velocidade`, `xm2.terreno`.
- 2026-12-14: passo 3. Poderes (seção "Poderes do passo 3"), teste `teste_poderes`, `xm2.solido`/`mapa_txt`,
  gerador `patch/gerar_raio.py`.
- 2026-12-14: passo 2. Ajustes fáceis (tabela "Ajustes do passo 2"), testes `teste_ajustes` e `teste_clone`,
  atalhos de teste no `xm2.py`.
- 2026-12-14: passo 1. 2P a 60 passadas (`PASSADAS_2P`), corrida do VBlank corrigida (`NovoWaitVBlank`),
  ferramentas `caca_overclock.py` e `cenas_overclock.py`, testes `teste_ritmo_2p`, `teste_overclock_tela`,
  critério de lentidão a 400% no `teste_velocidade`.

- 2026-12-14: passo 0. ROM importada, Ghidra com cobertura de 13 execuções do MAME + 3621 entradas e
  nomes da xmen2disasm, mapa de RAM conferido, IPS comparados, bateria passando, experimentos de 2P a 60
  e troca de X-Men no meio da fase.
- 2026-12-14: acabamento do passo 4. Espelho das faixas nas telas fixas e na sala AvalonA2 (`EspelhoFaixas`),
  sprites só nas faixas somem fora das fases; framerate do título medido: igual ao original. Aparelho de teste a 500% no Wide.
- 2026-12-16: a sonda do Wide, o preenchimento das variáveis de largura e a espera do VBlank saíram do `patch/` para
  `ferramentas/asm/nucleo.inc` (macros `SondaWide`, `MargemWide`, `EsperaVBlank`). A ROM sai idêntica à da v0.16 ($70AB),
  também com `-D DORME=0` e `-D SEM_WIDE=1`.

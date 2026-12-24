; ---------------------------------------------------------------------------
; Passo 5: troca dinâmica de personagem (pool de X-Men, sem seleção, sem vidas)
; ---------------------------------------------------------------------------
; Incluído pelo main.asm. Regras em "Troca dinâmica do passo 5"; endereços e medições no NOTAS.md
; ("Troca dinâmica do passo 5"). Nomes da xmen2disasm (crabsmack, MIT).
;
; - Pool: vida por X-Men (XP_VIDA), global para os dois jogadores. O objeto do jogador guarda a vida
;   do X-Men que está em campo; SincPool copia para o pool a cada passada.
; - Fileira de rostos (AbreFileira): laço modal, como a pausa do jogo (Pause_Loop): o jogo para,
;   a tabela de sprites recebe na frente os rostos, as barras e o cursor, e volta ao fechar.
; - Troca: Player_SetCharacter ($005FA2), a rotina com que o jogo põe o 2P no meio da Sibéria.
; - Morte: XPlayer_DeathDone não encerra a cena enquanto há X-Men livre; quem morreu escolhe.
;   Morreram todos: a cena acaba (como no original) e Game_SceneLoop a recomeça com o pool cheio.
; - Sem seleção: PlayerSelect_Run volta na hora (cada jogador segue com o último X-Men).

; Configuração (sensação)
SEGURAR_START   equ     20              ; quadros com START seguro (controle de 3 botões) até abrir a fileira;
                                        ; soltar antes disso pausa
ESPERA_PARADO   equ     30              ; quadros parado no chão até a troca liberar (0,5 s, como o LOOK_ESPERA)
TOQUE_A         equ     15              ; A seguro ao entrar: até aqui é o toque que confirmou o rosto, não carga
VIDA_FASE       equ     $700            ; vida de cada X-Men no começo da fase (a do original)
VIDA_REVIVE     equ     $900            ; vida do X-Men revivido pelo DNA cheio

; RAM do mod: $FFFE80-$FFFEFF (fila de DMA do jogo: só chegaria aqui com 44 pedidos; máx. medido 9+8)
XP_MAGICO       equ     $FFFE80         ; word: XP_OK = pool montado (jogo novo); outro = mod desligado
XP_VIDA         equ     $FFFE82         ; 7 words: vida de cada X-Men (0 = morto)
XP_ORDEM        equ     $FFFE90         ; 7 bytes: 0 = vivo; n = n-ésimo a morrer (o DNA cheio revive o menor)
XP_NMORTES      equ     $FFFE97         ; byte: mortes desde o último pool cheio
XP_PARADO       equ     $FFFE98         ; 2 bytes (P1, P2): quadros parado no chão (até ESPERA_PARADO = liberado)
XP_ENTRA        equ     $FFFE9A         ; 2 bytes: 1+ = acabou de entrar ou trocar e ainda não agiu (liberado)
XP_VIDAANT      equ     $FFFE9C         ; 2 words: vida na passada anterior (menor = tomou dano)
XP_SEGURA       equ     $FFFEA0         ; 2 bytes: pedido de troca guardado (buffer, v0.18). 6 botões: 1 = Z seguro desde
                                        ; um aperto. 3 botões: 1-19 = quadros com START seguro (soltar pausa), 20 =
                                        ; pedido, $FF = já usado. Some ao soltar, na pausa, na morte e no começo da fase
XP_PEND         equ     $FFFEA2         ; byte: bit 0/1 = P1/P2 morreu e tem de escolher
XP_REINICIA     equ     $FFFEA3         ; byte: 1 = morreram todos, recomeçar a fase no fim da cena
XP_JUNTO        equ     $FFFEA4         ; byte: bit 0/1 = P1/P2 pediu a troca com a fileira do outro aberta
XP_ABERTA       equ     $FFFEA5         ; byte: 1 = fileira aberta, 2 = menu da pausa 2P (testes)
XP_CURSOR       equ     $FFFEA6         ; byte: X-Men sob o cursor (testes)
XP_QUEM         equ     $FFFEA7         ; byte: jogador da fileira aberta (testes)
XP_TROCAS       equ     $FFFEA8         ; word: trocas feitas (testes)
XP_ULT          equ     $FFFEAA         ; byte: última entrada da tabela de sprites deslocada
XP_N            equ     $FFFEAB         ; byte: rostos na fileira
XP_LISTA        equ     $FFFEAC         ; 7 bytes: X-Men de cada rosto, da esquerda à direita
XP_MENU         equ     $FFFEB3         ; byte: item do menu da pausa 2P (0 CONTINUE, 1 REMOVE 2P)
XP_FIMRAM       equ     $FFFEB4
XP_PULADAS      equ     $FFFEE4         ; word: cenas de seleção vazias puladas (testes)
XP_DEMO         equ     $FFFEE6         ; byte: 1 = demonstração rodando (Game_PlayAttractDemo, em volta da cena)
J_RETOMA        equ     $FFC66E         ; g_ResumeSceneIndex (>= 0: seleção pós-morte)
J_P2VIDA_CENA   equ     $FFC66A         ; g_P2Health
JT_SNDSTOP      equ     $5242           ; Snd_StopAll
JT_CHARIDX      equ     $42             ; Player_CharIndexOf(obj) -> d0
XP_OK           equ     $5850

; Jogo
J_P1            equ     $FFEAA8         ; g_Player1 (= -$1758(a5): ponteiros de objeto têm sinal)
J_P2            equ     $FFE9B8         ; g_Player2 (= -$1848(a5))
J_CHAR          equ     $FFC644         ; g_P1CharIndex; +1 = g_P2CharIndex
J_P1VIDA_CENA   equ     $FFC66C         ; g_P1Health (P2 em $FFC66A)
J_CENA          equ     $FFCC64         ; g_SceneIndex
J_FIMCENA       equ     $FFCC66         ; g_SceneExitTimer
J_CAMSNAP       equ     $FFC96E         ; -$3892(a5), o StateRejoin liga antes do PlaceAtSafePos
J_CAMATIVA      equ     $FFC970         ; g_CamActive: o laço só chama a câmera com ele ligado
J_CAMERA        equ     $FFCC4A         ; g_Camera (objeto CAMERA: +$24 alvo, +$4A travas de eixo)
J_FADE          equ     $FFC7FE         ; g_PalFadeActive
J_DEMO          equ     $FFC7E6         ; g_DemoActive
J_MUDO          equ     $FFE954         ; g_SndMute (demos)
J_PAUSA         equ     $FFC904         ; g_PauseHandler
PAUSA_NORMAL    equ     $200+$3FB2      ; Pause_Check pela tabela de saltos (Level_Load põe este)
J_QFASE         equ     $FFC7DC         ; g_LevelFrame: passadas do laço da fase
J_PASSO2        equ     $FFC922         ; g_TwoPlayerStep (passo duplo: a passada vale 2 quadros)
J_HUDLINK       equ     $FFE229         ; g_SpriteTable+3: o Pause_Check exige o HUD
J_HUD           equ     $FFC94E         ; g_HudDirty
J_INTRO_TEMPO   equ     $FFC6F6         ; g_SceneVar3B0A: Sibéria ligada sem jogador (demonstração de boot)
J_VBLANK        equ     $FFC7F0         ; long: contador de VBlank
J_TICK          equ     $FFC7F8         ; g_FrameTick
J_DMA           equ     $FFE4B6         ; g_DmaFlushReq
J_SPR           equ     $FFE226         ; g_SpriteTable (80 x 8)
J_SPRLAST       equ     $FFE222         ; g_SprLast
J_SPRIDX        equ     $FFE21E         ; g_SprIndex
J_HELD          equ     $FFC7CA         ; g_Pad1Held (P2 = -2)
J_PRESSED       equ     $FFC7DA         ; g_Pad1Pressed (P2 = -2)
J_LATCH         equ     $FFC7D2         ; g_Pad1Latch (P2 = -2)
J_RAW           equ     $FFFA58         ; g_Pad1Raw (P2 = +2): $4000 6 botões, $8000 sem controle
MAGNETO_DESDE   equ     18              ; PlayerSelect_Run: 7 rostos com g_SceneIndex >= 18

F_SETCHAR       equ     $005FA2         ; Player_SetCharacter(classe, jogador)
F_SAFEESC       equ     $1F413E         ; XClimber_PlaceAtSafePos: o +$9E das classes que escalam
F_REJOIN        equ     $1F0834         ; XPlayer_StateRejoin (reaparece no ponto seguro do parceiro ou no seu)
F_GAMBITCARTAS  equ     $1D0270         ; Gambit_ClearCards(jogador)
F_HUDREDRAW     equ     $000262         ; HUD_Redraw (sem P2: arte do PRESS START em $FA00)
F_PAUSASPR      equ     $15C306         ; Pause_LoadSprite (tiles do PAUSE em $794)
JT_PADUPDATE    equ     $50FA
JT_WAITVBLANK   equ     $5112
JT_QUEUEDMA     equ     $51DA
JT_SNDPAUSA     equ     $5232
JT_SNDVOLTA     equ     $523A
JT_ENDAFTER     equ     $4F8A
JT_SOLTA        equ     $4E7A           ; Obj_Detach
JT_TIMERFREE    equ     $4FEA           ; Timer_Free
JT_RAND         equ     $417A
JT_DRAWPRIO     equ     $4F7A           ; DrawList_SetPriority(nó, na frente, camada, +6 & 8)
JT_SEED         equ     $4182           ; Rand_Seed(long)
JT_P1VIDA       equ     $4A             ; Player1_StartLife
J_SCNLOGO       equ     $FFC676         ; g_ScnLogoAndDemo (byte, id da cena do logo e demos)
J_SCNSIBERIA    equ     $FFC690         ; g_ScnSiberiaB1 (byte)
J_CENAFIXA      equ     $FFC93E         ; g_SceneIndexSet
J_P1VIDAS       equ     $FFC958         ; g_P1Lives (P2 = -2)
J_PROGRESSO     equ     $FFC5A2         ; g_ProgressFlags (bit 1: o jogo já foi assumido por um botão)
JT_CYCRAIO      equ     $4ACA           ; Cyclops_ResetBeams
JT_MAGTIROS     equ     $3DBA           ; MagnetoShots_Reset
MAG_BOMBA       equ     $FFE7AC         ; objetos únicos do Magneto (bomba de fluxo e raio)
MAG_RAIO        equ     $FFE8AE

; VRAM (livre em todas as fases, medido: NOTAS "Troca dinâmica do passo 5")
T_BARRAS        equ     $794            ; 5 barras + 2 cantos ($F280); o PAUSE usa $794-$79F
T_CANTO         equ     $799
T_SETA          equ     $7CC            ; no menu (letras em $7BC-$7CB)
T_MENU          equ     $7BC
ATR             equ     $A000           ; prioridade + paleta 1 (a dos jogadores e do HUD, igual em toda fase)

FILA_Y          equ     128+12          ; Y de hardware dos rostos do P1 (12 px do topo)
FILA_ALT        equ     23              ; do alto dos rostos à última linha das barras (18 + 5)
FILA_Y2         equ     128+224-12-FILA_ALT ; P2: as barras acabam a 12 px da borda de baixo
CENTRO_X        equ     288             ; X de hardware do meio da tela, igual no normal e no Wide

; ---------------------------------------------------------------------------
; Ganchos
; ---------------------------------------------------------------------------
        hook    $1FA682, EntradaMod, 44         ; START de P1/P2 -> pausa (Level_FrameLoop)
        hookjmp $1F0444, MorteSolta, 10         ; XPlayer_DeathDone: sai do elevador e devolve o timer
        hookjmp $1F046E, MorteFim, 6            ; XPlayer_DeathDone: decide se a cena acaba
        hook    $005D2C, FimCena, 6             ; Game_SceneLoop depois de cada cena
        hookjmp $0656B0, SemSelecao, 8          ; PlayerSelect_Run
        hook    $005EE4, DemoLiga, 6            ; Game_PlayAttractDemo: move.b #1,g_SndMute antes da cena
        hook    $005EF8, DemoFim, 8             ; idem: clr.b g_SndMute + jsr Cyclops_ResetBeams depois
        hookjmp $066F44, PulaSelecao, 8         ; PlayerSelect_RunScene: cena de seleção vazia entre fases
        hookjmp $066F28, PulaClone, 8           ; CerebroClone_RunScene (38): idem, sem texto
        hookjmp $005C7C, JogoNovo, 8            ; Game_ResetPlayers
        hookjmp $0FD64E, NascerP1, 10           ; SiberiaB1_InstallHooks: Rand_Seed + Player1_StartLife
        hookjmp $1FA39A, MostraPress, 6         ; Level_FrameLoop: PRESS START do P2 (o original só na abertura)

        novo
; ---------------------------------------------------------------------------
; Utilidades
; ---------------------------------------------------------------------------
; Mod ligado? Z = 1 se sim (pool montado, fora das demonstrações).
ModLigado:
        cmpi.w  #XP_OK,(XP_MAGICO).w
        bne.s   .nao
        tst.b   (J_DEMO).w
        bne.s   .nao
        tst.b   (XP_DEMO).w             ; não o g_SndMute: a AvalonB1 liga o mudo na câmera de abertura
        bne.s   .nao
        cmp.b   d0,d0                   ; Z = 1
.nao:   rts

; Demonstrações: o Game_PlayAttractDemo ($005EB8) é quem roda as 4 demos (logo/título); liga o g_SndMute antes
; da cena e desliga depois. O g_DemoActive sozinho não basta (o START que pula a demo o zera e a cena ainda
; anda até acabar), e o g_SndMute também liga em fase de verdade (AvalonB1, até a câmera de abertura acabar).
DemoLiga:
        move.b  #1,($200-$18AC).w       ; g_SndMute (o que o gancho cobriu)
        move.b  #1,(XP_DEMO).w
        rts
DemoFim:
        clr.b   ($200-$18AC).w
        clr.b   (XP_DEMO).w
        jmp     ($200+$4ACA).l          ; Cyclops_ResetBeams (o jsr coberto; volta pelo rts dele)

; a4 = objeto do jogador d7 (0/1)
ObjJogador:
        lea     (J_P1).w,a4
        tst.b   d7
        beq.s   .p1
        lea     (J_P2).w,a4
.p1:    rts

; Z = 0 se o objeto a4 está em jogo e vivo (+4 & $C000 = $8000 e vida > 0)
EmJogo:
        move.w  (4,a4),d0
        andi.w  #$C000,d0
        cmpi.w  #$8000,d0
        bne.s   .nao
        tst.w   ($68,a4)
        ble.s   .nao
        moveq   #1,d0                   ; Z = 0
        rts
.nao:   moveq   #0,d0                   ; Z = 1
        rts

; Copia a vida de quem está em jogo para o pool (vida <= 0 vira 0).
SincPool:
        movem.l d0-d1/d7/a0/a4,-(sp)
        moveq   #1,d7
.cada:  bsr.s   ObjJogador
        lea     (J_CHAR).w,a0
        moveq   #0,d1
        move.b  (a0,d7.w),d1
        cmpi.b  #6,d1
        bhi.s   .prox
        move.w  (4,a4),d0
        andi.w  #$C000,d0
        cmpi.w  #$8000,d0
        bne.s   .prox
        move.w  ($68,a4),d0
        bge.s   .pos
        moveq   #0,d0
.pos:   add.w   d1,d1
        lea     (XP_VIDA).w,a0
        move.w  d0,(a0,d1.w)
.prox:  dbf     d7,.cada
        movem.l (sp)+,d0-d1/d7/a0/a4
        rts

; Pool cheio: todo X-Men com pelo menos VIDA_FASE, nenhum morto.
EnchePool:
        movem.l d0/a0,-(sp)
        lea     (XP_VIDA).w,a0
        moveq   #6,d0
.v:     cmpi.w  #VIDA_FASE,(a0)
        bge.s   .ok
        move.w  #VIDA_FASE,(a0)
.ok:    addq.l  #2,a0
        dbf     d0,.v
        clr.l   (XP_ORDEM).w
        clr.l   (XP_ORDEM+4).w          ; ORDEM 0-6 e NMORTES
        clr.b   (XP_PEND).w
        movem.l (sp)+,d0/a0
        rts

; Monta XP_LISTA/XP_N com os X-Men que o jogador d7 pode escolher: vivos no pool, não o do outro
; jogador, e o Magneto só a partir da cena MAGNETO_DESDE. d0 = quantos.
MontaLista:
        movem.l d1-d3/a0-a1,-(sp)
        lea     (J_CHAR).w,a0
        moveq   #1,d2
        eor.b   d7,d2
        move.b  (a0,d2.w),d2            ; X-Men do outro jogador ($FF = nenhum)
        lea     (XP_VIDA).w,a0
        lea     (XP_LISTA).w,a1
        moveq   #0,d0
        moveq   #0,d1
.c:     cmpi.b  #6,d1
        bne.s   .naomag
        cmpi.w  #MAGNETO_DESDE,(J_CENA).w
        blt.s   .prox
.naomag:
        cmp.b   d2,d1
        beq.s   .prox
        move.w  d1,d3
        add.w   d3,d3
        tst.w   (a0,d3.w)
        ble.s   .prox
        move.b  d1,(a1)+
        addq.w  #1,d0
.prox:  addq.w  #1,d1
        cmpi.w  #7,d1
        blt.s   .c
        move.b  d0,(XP_N).w
        movem.l (sp)+,d1-d3/a0-a1
        rts

; QueueDma(a0 = origem, d0 = VRAM, d1 = bytes)
Dma:
        movem.l d0-d1/a0-a1,-(sp)
        move.l  d1,-(sp)
        move.l  d0,-(sp)
        move.l  a0,-(sp)
        jsr     ($200+JT_QUEUEDMA).l
        lea     ($C,sp),sp
        movem.l (sp)+,d0-d1/a0-a1
        rts

; Limpa os objetos únicos do X-Men d1 do jogador a4 antes de ele sair de campo:
; raio do Cyclops, cartas do Gambit, bomba e raio do Magneto. Os campos do Nightcrawler
; (+$E0..+$EB, passo 3) são zerados depois do Player_SetCharacter (LimpaCampos).
LimpaObjetos:
        movem.l d0-d2/a0-a2,-(sp)
        cmpi.b  #1,d1
        bne.s   .gambit
        jsr     ($200+JT_CYCRAIO).l
        bra.s   .fim
.gambit:
        cmpi.b  #2,d1
        bne.s   .magneto
        move.l  a4,-(sp)
        jsr     (F_GAMBITCARTAS).l
        addq.l  #4,sp
        bra.s   .fim
.magneto:
        cmpi.b  #6,d1
        bne.s   .fim
        lea     (MAG_BOMBA).w,a2
        bsr.s   .mata
        lea     (MAG_RAIO).w,a2
        bsr.s   .mata
        jsr     ($200+JT_MAGTIROS).l
.fim:   movem.l (sp)+,d0-d2/a0-a2
        rts
.mata:  move.w  (4,a2),d0               ; ativo? Kill (slot $52), como o Player_SetCharacter faz
        andi.w  #$C000,d0
        cmpi.w  #$8000,d0
        bne.s   .nada
        tst.l   (a2)
        beq.s   .nada
        move.l  a2,-(sp)
        movea.l (a2),a0
        movea.l ($52,a0),a1
        jsr     (a1)
        addq.l  #4,sp
.nada:  rts

; Campos do mod e do Cyclops no fim do objeto (passo 3: vigia do Nightcrawler; o Cyclops usa +$E0)
LimpaCampos:
        clr.l   ($E0,a4)
        clr.l   ($E4,a4)
        clr.l   ($E8,a4)
        clr.l   ($EC,a4)
        rts

; ---------------------------------------------------------------------------
; Põe o X-Men d6 no jogador d7 (troca em campo, volta depois de morrer ou entrada do 2P).
; ---------------------------------------------------------------------------
PoeXMen:
        movem.l d0-d7/a0-a4,-(sp)
        bsr     ObjJogador
        lea     (J_CHAR).w,a3
        move.b  (a3,d7.w),d1            ; X-Men de antes
        bsr     EmJogo
        sne     d5                      ; d5 = em campo (troca)
        cmpi.b  #6,d1
        bhi.s   .semvelho
        bsr     LimpaObjetos
.semvelho:
        ; ponto seguro (+$94 segmento, +$98/+$9A x/y, +$C0 modo de escalada): o do parceiro se ele
        ; está em campo, senão o do próprio (o Init do Player_SetCharacter não o preserva)
        movea.l a4,a2
        tst.b   d5
        bne.s   .guarda
        lea     (J_P2).w,a2
        tst.b   d7
        beq.s   .pc
        lea     (J_P1).w,a2
.pc:    exg     a2,a4
        bsr     EmJogo
        exg     a2,a4
        bne.s   .guarda
        movea.l a4,a2
.guarda:
        move.l  ($94,a2),d2
        move.l  ($98,a2),d3
        ; o +$C0 só é modo de escalada em quem escala (Beast, Wolverine, Psylocke, Nightcrawler): no
        ; Cyclops e no Gambit é outra conta, e o Beast que entrava depois "agarrava" o chão e ia parar
        ; fora do mapa. Só os bits 4-5 (modo salvo), como no XPlayer_StateRejoin
        moveq   #0,d4
        movea.l (a2),a0
        cmpi.l  #F_SAFEESC,($9E,a0)
        bne.s   .semmodo
        moveq   #$30,d4
        and.w   ($C0,a2),d4
.semmodo:
        ; bit 31 de d4: prioridade do sprite (+$2E bit 2, na frente do plano A). Quem a liga é a fase, ao pôr
        ; os jogadores no começo ou num gatilho; o Init a zera e o Player_SetCharacter só a copia do parceiro
        btst    #2,($2E,a2)
        beq.s   .semprio
        bset    #31,d4
.semprio:
        moveq   #0,d0
        move.b  d6,d0
        lsl.w   #2,d0
        lea     ClassesXMen(pc),a0
        tst.b   d7
        bne.s   .p2
        pea     (J_P1).w
        bra.s   .cls
.p2:    pea     (J_P2).w
.cls:   move.l  (a0,d0.w),-(sp)
        movem.l d2-d4/a2,-(sp)          ; o Player_SetCharacter pode usar estes
        move.l  (20,sp),-(sp)           ; jogador
        move.l  (20,sp),-(sp)           ; classe
        jsr     (F_SETCHAR).l
        addq.l  #8,sp
        movem.l (sp)+,d2-d4/a2
        addq.l  #8,sp
        bsr     LimpaCampos             ; a posição (+8/+$C) continua a de onde ele estava
        move.b  d6,(a3,d7.w)
        moveq   #0,d0
        move.b  d6,d0
        add.w   d0,d0
        lea     (XP_VIDA).w,a0
        move.w  (a0,d0.w),($68,a4)      ; vida do pool (não a $700 do Player_SetCharacter)
        tst.b   d5
        bne.w   .troca
        ; fora de campo (morreu ou entrou): reaparece no ponto seguro do parceiro, ou no seu
        move.l  d2,($94,a4)
        move.l  d3,($98,a4)
        movea.l (a4),a0
        cmpi.l  #F_SAFEESC,($9E,a0)
        beq.s   .escala
        tst.w   d4                      ; ponto seguro numa parede ou teto, e quem entra não escala
        bne.s   .noar
        bra.s   .modook
.escala: andi.w #$FFCF,($C0,a4)
        or.w    d4,($C0,a4)
.modook:
        ; o ponto seguro pode não servir: ainda não há nenhum (a CloneA2 começa caindo, +$94 = 0, e
        ; quem voltava ficava pendurado no ar para sempre) ou ficou onde a câmera não vai mais (a sala
        ; de antes do teleporte). Aí entra no ar, onde está o parceiro ou onde morreu, e cai
        tst.l   d2
        beq.s   .noar
        move.l  d3,d0
        swap    d0                      ; x seguro
        move.w  d3,d1                   ; y seguro
        bsr     NoAlcance
        bne.s   .seguro
        move.l  (8,a2),d0
        asr.l   #8,d0
        move.l  ($C,a2),d1
        asr.l   #8,d1
        bsr     NoAlcance
        beq.s   .seguro
.noar:  move.l  (8,a2),(8,a4)
        move.l  ($C,a2),($C,a4)
        move.b  ($42,a2),($42,a4)       ; camada
        move.w  #60,($6A,a4)            ; invencível, como no PlaceAtSafePos
        move.b  #1,(J_CAMSNAP).w
        bra.w   .hud
.seguro:
        cmpa.l  a2,a4
        beq.s   .sozinho
        move.l  #F_REJOIN,($5C,a4)      ; o StateRejoin copia o ponto do parceiro
        bra.s   .hud
.sozinho:                               ; sem parceiro o StateRejoin copiaria zeros: faz o resto dele
        moveq   #0,d0
        move.w  d3,d0
        ext.l   d0
        lsl.l   #8,d0
        move.l  d0,($C,a4)
        swap    d3
        move.w  d3,d0
        ext.l   d0
        lsl.l   #8,d0
        move.l  d0,(8,a4)
        move.b  #1,(J_CAMSNAP).w
        movea.l (a4),a0
        move.l  ($9E,a0),($5C,a4)       ; PlaceAtSafePos roda na passada do objeto
        bra.s   .hud
.troca: addq.w  #1,(XP_TROCAS).w
.hud:   bsr     PoePrioridade
        bsr     LiberaTroca
        bsr.s   AcordaCamera
        moveq   #1,d0
        lsl.b   d7,d0
        not.b   d0
        and.b   d0,(XP_PEND).w
        move.b  #1,(J_HUD).w
        movem.l (sp)+,d0-d7/a0-a4
        rts

; Z = 0 se a câmera alcança o ponto (d0, d1) em px, o pé do jogador: dentro dos limites dela
; (g_CamMin/Max + a tela) e, no eixo travado (+$4A bits 0/1: arena de chefe), dentro da vista atual.
NoAlcance:
        movem.l d2-d3/a0,-(sp)
        movea.l (J_CAMERA).w,a0
        move.w  ($FFC770).w,d2          ; g_CamMinX
        move.w  ($FFC772).w,d3          ; g_CamMaxX
        btst    #0,($4B,a0)
        beq.s   .x
        move.w  ($FFCD72).w,d2
        move.w  d2,d3
.x:     subi.w  #48,d2                  ; folga: a margem da vista larga
        addi.w  #320+48,d3
        cmp.w   d2,d0
        blt.s   .nao
        cmp.w   d3,d0
        bgt.s   .nao
        move.w  ($FFC76C).w,d2          ; g_CamMinY
        move.w  ($FFC76E).w,d3          ; g_CamMaxY
        btst    #1,($4B,a0)
        beq.s   .y
        move.w  ($FFCD70).w,d2
        move.w  d2,d3
.y:     addi.w  #224+48,d3
        cmp.w   d2,d1
        blt.s   .nao
        cmp.w   d3,d1
        bgt.s   .nao
        moveq   #1,d0
        bra.s   .fim
.nao:   moveq   #0,d0
.fim:   movem.l (sp)+,d2-d3/a0          ; não mexe nos flags
        rts

; Câmera depois que alguém entra em campo (a4). O Cam_DefaultUpdate ($161816) zera g_CamActive quando
; ninguém está vivo e só o Level_Load a religa: no original a morte do último recarrega a fase; aqui
; ele volta na mesma fase e a câmera ficava parada para sempre (bug da v0.9, chefe da Sentinela).
; E a de um jogador só segue o alvo +$24: se ele é o parceiro e morreu, passa a ser quem voltou.
AcordaCamera:
        movem.l a0-a1,-(sp)
        move.b  #1,(J_CAMATIVA).w
        movea.l (J_CAMERA).w,a0
        movea.l ($24,a0),a1
        cmpa.l  a4,a1
        beq.s   .fim
        cmpa.w  #J_P1&$FFFF,a1
        beq.s   .parc
        cmpa.w  #J_P2&$FFFF,a1
        bne.s   .fim                    ; sem alvo (2P) ou um objeto da fase: não mexe
.parc:  move.w  (4,a1),d0
        andi.w  #$C000,d0
        cmpi.w  #$8000,d0
        beq.s   .fim
        move.l  a4,($24,a0)
        move.b  #1,(J_CAMSNAP).w
.fim:   movem.l (sp)+,a0-a1
        rts

; Prioridade do sprite do jogador a4 = bit 31 de d4, ligada ou desligada, no objeto e na ordem da lista de
; desenho. Sem isto quem entrava sumia atrás do cenário nas fases que põem o jogador na frente do plano A
; (bug da v0.16: SentinelsA1, BaniMazaA2, SpaceB1, SpaceA1, CloneA1, CloneA5 e o fim da AvalonB2).
PoePrioridade:
        movem.l d0-d2/a0-a1,-(sp)
        bclr    #2,($2E,a4)
        moveq   #0,d2
        tst.l   d4
        bpl.s   .atras
        bset    #2,($2E,a4)
        moveq   #1,d2
.atras: moveq   #8,d0                   ; como o XPlayer_Move quando a camada muda
        and.w   (6,a4),d0
        move.l  d0,-(sp)
        moveq   #0,d0
        move.b  ($42,a4),d0
        move.l  d0,-(sp)
        move.l  d2,-(sp)
        move.w  ($88,a4),d0             ; nó da lista (-1 = fora dela: a rotina ignora)
        ext.l   d0
        move.l  d0,-(sp)
        jsr     ($200+JT_DRAWPRIO).l
        lea     ($10,sp),sp
        movem.l (sp)+,d0-d2/a0-a1
        rts

ClassesXMen:                            ; descritor de classe por índice (long em $200 + jt + 2)
        dc.l    $11339A, $11398E, $113894, $113496, $11359A, $11369A, $11379A

; ---------------------------------------------------------------------------
; Tabela de sprites: abre espaço na frente (d7 = quantas entradas) e devolve no fim.
; A cadeia do jogo (HUD nas entradas 0-1 ou 0-3, depois os objetos, ligações i -> i+1) desce d7
; posições; o que passar da entrada 79 fica de fora enquanto a fileira está aberta.
; ---------------------------------------------------------------------------
AbreEspaco:
        movem.l d0-d4/a0-a2,-(sp)
        lea     (-80,sp),sp
        movea.l sp,a2
        lea     (J_SPR).w,a0
        moveq   #0,d0
        moveq   #0,d1
.anda:  move.b  d0,(a2,d1.w)
        addq.w  #1,d1
        cmpi.w  #80,d1
        bge.s   .fimanda
        move.w  d0,d2
        lsl.w   #3,d2
        move.b  (3,a0,d2.w),d0
        bne.s   .anda
.fimanda:
        moveq   #80,d2
        sub.w   d7,d2
        cmp.w   d2,d1
        ble.s   .m
        move.w  d2,d1                   ; d1 = quantas entradas descem
.m:     move.w  d1,d3
        subq.w  #1,d3
.copia: moveq   #0,d0
        move.b  (a2,d3.w),d0
        lsl.w   #3,d0
        move.w  d3,d2
        add.w   d7,d2
        move.w  d2,d4
        lsl.w   #3,d2
        move.l  (a0,d0.w),(a0,d2.w)
        move.l  (4,a0,d0.w),(4,a0,d2.w)
        addq.w  #1,d4
        move.w  d3,d0
        addq.w  #1,d0
        cmp.w   d1,d0
        bne.s   .lk
        moveq   #0,d4
.lk:    move.b  d4,(3,a0,d2.w)
        dbf     d3,.copia
        add.w   d7,d1
        subq.w  #1,d1
        move.b  d1,(XP_ULT).w
        lea     (80,sp),sp
        movem.l (sp)+,d0-d4/a0-a2
        rts

; Desfaz o fim da cadeia deslocada (a última entrada volta a ligar na seguinte, como o jogo espera)
FechaEspaco:
        moveq   #0,d0
        move.b  (XP_ULT).w,d0
        cmpi.b  #79,d0
        bcc.s   .fim
        lea     (J_SPR).w,a0
        move.w  d0,d1
        lsl.w   #3,d1
        addq.b  #1,d0
        move.b  d0,(3,a0,d1.w)
.fim:   rts

; Entrada d6 da tabela (a1 avança): y d0, tamanho d1, atributo d2, x d3
PoeSpr:
        move.w  d0,(a1)+
        move.b  d1,(a1)+
        move.b  d6,(a1)+
        move.w  d2,(a1)+
        move.w  d3,(a1)+
        addq.b  #1,d6
        rts

; Lê o controle do jogador d7: d4 = segurados, d5 = apertados agora
LePad:
        move.w  d7,d0
        add.w   d0,d0
        lea     (J_HELD).w,a0
        suba.w  d0,a0
        move.w  (a0),d4
        lea     (J_PRESSED).w,a0
        suba.w  d0,a0
        move.w  (a0),d5
        rts

; Consome os botões dos dois jogadores (o que confirmou a fileira não vira golpe/pulo)
ConsomePad:
        andi.w  #$FF00,(J_LATCH).w
        andi.w  #$FF00,(J_LATCH-2).w
        clr.w   (J_PRESSED).w
        clr.w   (J_PRESSED-2).w
        rts

; Um quadro de laço modal: manda sprites e fila de DMA, espera o VBlank, lê os controles.
QuadroModal:
        clr.b   (J_TICK).w
        move.b  #1,(J_DMA).w
        jsr     ($200+JT_WAITVBLANK).l
        jsr     ($200+JT_PADUPDATE).l
        rts

; ---------------------------------------------------------------------------
; Fileira de rostos. d7 = jogador, d6 = modo: 0 confirma soltando START, 1 soltando Z,
; 2 confirma apertando START/A/B/C (morte e entrada do 2P). Devolve d6 = X-Men escolhido
; ($FF = nenhum).
; ---------------------------------------------------------------------------
AbreFileira:
        movem.l d0-d5/d7/a0-a4,-(sp)
        link    a6,#-40                 ; -40..-9 HUD guardado, -6 modo, -7 soltos, -2 cursor
        move.w  d6,(-6,a6)              ; modo
        clr.b   (-7,a6)                 ; modo 2: os botões já foram soltos?
        bsr     MontaLista
        tst.w   d0
        beq     .nenhum
        ; arte: rostos da lista nos lugares 0..n-1, barras e cantos
        lea     (XP_LISTA).w,a2
        lea     LugaresRosto(pc),a3
        move.w  d0,d3
        subq.w  #1,d3
.arte:  moveq   #0,d0
        move.b  (a2)+,d0
        lsl.w   #7,d0
        lea     ArteRostos(pc),a0
        adda.w  d0,a0
        move.w  (2,a3),d0
        addq.l  #4,a3
        move.l  #128,d1
        bsr     Dma
        dbf     d3,.arte
        lea     ArteBarras(pc),a0
        move.l  #T_BARRAS*32,d0
        move.l  #7*32,d1
        bsr     Dma
        ; cursor no X-Men atual (troca) ou no primeiro
        lea     (J_CHAR).w,a0
        move.b  (a0,d7.w),d0
        lea     (XP_LISTA).w,a0
        moveq   #0,d1
        moveq   #0,d2
        move.b  (XP_N).w,d2
.acha:  cmp.b   (a0,d1.w),d0
        beq.s   .achou
        addq.w  #1,d1
        cmp.w   d2,d1
        blt.s   .acha
        moveq   #0,d1
.achou: move.w  d1,(-2,a6)              ; cursor (posição na lista)
        ; guarda o HUD (entradas 0-3) e abre 3n+4 entradas
        lea     (J_SPR).w,a0
        lea     (-40,a6),a1
        moveq   #7,d0
.gh:    move.l  (a0)+,(a1)+
        dbf     d0,.gh
        moveq   #0,d0
        move.b  (XP_N).w,d0
        move.w  d0,d1
        add.w   d0,d0
        add.w   d1,d0
        addq.w  #4,d0
        move.w  d7,-(sp)
        move.w  d0,d7
        bsr     AbreEspaco
        move.w  (sp)+,d7
        move.b  #1,(XP_ABERTA).w
        move.b  d7,(XP_QUEM).w
        ; os dois apertaram na mesma passada: o P1 vai primeiro e o pedido do P2 fica guardado
        clr.b   (XP_JUNTO).w
        tst.b   d7
        bne.s   .laco
        bsr     OuveOutro
.laco:  bsr     DesenhaFileira
        bsr     QuadroModal
        bsr     OuveOutro
        bsr     LePad
        moveq   #0,d0
        move.b  (XP_N).w,d0
        move.w  (-2,a6),d1
        btst    #2,d5                   ; esquerda
        beq.s   .dir
        subq.w  #1,d1
        bge.s   .dir
        move.w  d0,d1
        subq.w  #1,d1
.dir:   btst    #3,d5                   ; direita
        beq.s   .mov
        addq.w  #1,d1
        cmp.w   d0,d1
        blt.s   .mov
        moveq   #0,d1
.mov:   move.w  d1,(-2,a6)
        move.w  (-6,a6),d0
        beq.s   .solta_start
        cmpi.w  #1,d0
        beq.s   .solta_z
        ; modo 2: espera soltar START/A/B/C, depois um aperto confirma
        andi.w  #$F0,d4
        tst.b   (-7,a6)
        bne.s   .aperto
        tst.w   d4
        bne     .laco
        st      (-7,a6)
        bra     .laco
.aperto:
        andi.w  #$F0,d5
        beq     .laco
        bra.s   .confirma
.solta_start:
        btst    #7,d4
        bne     .laco
        bra.s   .confirma
.solta_z:
        btst    #8,d4
        bne     .laco
.confirma:
        lea     (XP_LISTA).w,a0
        move.w  (-2,a6),d1
        moveq   #0,d6
        move.b  (a0,d1.w),d6
        ; devolve o HUD e o fim da cadeia
        lea     (J_SPR).w,a0
        lea     (-40,a6),a1
        moveq   #7,d0
.dh:    move.l  (a1)+,(a0)+
        dbf     d0,.dh
        bsr     FechaEspaco
        clr.b   (XP_ABERTA).w
        move.b  #1,(J_HUD).w
        bsr     ConsomePad
        bsr     PassaVez
        clr.b   (J_TICK).w
        bra.s   .sai
.nenhum:
        moveq   #-1,d6
.sai:   unlk    a6
        movem.l (sp)+,d0-d5/d7/a0-a4
        rts

; Com a fileira do jogador d7 aberta, o outro também pode pedir a troca: XP_JUNTO guarda o pedido enquanto
; ele segura o botão (Z; START no controle de 3 botões). Soltou: esquece, e o START não vira pausa.
OuveOutro:
        movem.l d0-d2/d4-d5/d7/a0,-(sp)
        eori.b  #1,d7
        bsr     LePad
        bsr.s   BotaoTroca
        btst    d1,d5
        beq.s   .segue
        bset    d7,(XP_JUNTO).w
.segue: btst    d1,d4
        bne.s   .fim
        bclr    d7,(XP_JUNTO).w
        lea     (XP_SEGURA).w,a0
        clr.b   (a0,d7.w)
.fim:   movem.l (sp)+,d0-d2/d4-d5/d7/a0
        rts

; Fechou a fileira de d7: no controle de 3 botões o START que o outro segura começa a contar agora.
PassaVez:
        movem.l d0-d1/d7/a0,-(sp)
        eori.b  #1,d7
        bsr.s   BotaoTroca
        cmpi.w  #7,d1
        bne.s   .fim                    ; 6 botões: o EntradaMod lê o XP_JUNTO
        bclr    d7,(XP_JUNTO).w
        beq.s   .fim
        lea     (XP_SEGURA).w,a0
        move.b  #1,(a0,d7.w)
.fim:   movem.l (sp)+,d0-d1/d7/a0
        rts

; d1 = bit do botão de troca do jogador d7: 8 (Z) no controle de 6 botões, 7 (START) no de 3
BotaoTroca:
        move.w  d7,d0
        add.w   d0,d0
        lea     (J_RAW).w,a0
        moveq   #7,d1
        btst    #6,(a0,d0.w)
        beq.s   .tres
        moveq   #8,d1
.tres:  rts

; tile e endereço na VRAM de cada lugar da fileira (2P: só os 6 primeiros; $7DA-$7E7 é do HUD do P2)
LugaresRosto:
        dc.w    $7BC, $F780, $7C0, $F800, $7C4, $F880, $7C8, $F900, $7CC, $F980
        dc.w    $79B, $F360, $7E4, $FC80

; Escreve na frente da tabela: n rostos, 2n meias barras, 4 cantos. (-2,a6) = cursor.
DesenhaFileira:
        movem.l d0-d7/a0-a4,-(sp)
        lea     (FILA_Y).w,a4           ; a4 = y da fileira: P1 em cima, P2 embaixo
        tst.b   (XP_QUEM).w
        beq.s   .alto
        lea     (FILA_Y2).w,a4
.alto:
        lea     (J_SPR).w,a1
        moveq   #1,d6                   ; ligação da entrada 0
        moveq   #0,d7
        move.b  (XP_N).w,d7
        move.w  d7,d3                   ; x do primeiro: CENTRO_X - (24n - 8)/2
        mulu.w  #24,d3
        subq.w  #8,d3
        lsr.w   #1,d3
        neg.w   d3
        addi.w  #CENTRO_X,d3
        move.w  d3,d5                   ; d5 = x do rosto 0
        lea     (XP_LISTA).w,a2
        lea     LugaresRosto(pc),a3
        moveq   #0,d4                   ; i
.rosto: move.w  a4,d0
        moveq   #5,d1                   ; 2x2
        move.w  (a3),d2
        addq.l  #4,a3
        ori.w   #ATR,d2
        bsr     PoeSpr
        ; barra: vida * 8 / $900, arredondada; vivo mostra pelo menos 1
        moveq   #0,d0
        move.b  (a2)+,d0
        add.w   d0,d0
        lea     (XP_VIDA).w,a0
        move.w  (a0,d0.w),d0
        ble.s   .vazia
        mulu.w  #8,d0
        addi.l  #$480,d0
        divu.w  #$900,d0
        cmpi.w  #8,d0
        bls.s   .lim
        moveq   #8,d0
.lim:   tst.w   d0
        bne.s   .meio
        moveq   #1,d0
        bra.s   .meio
.vazia: moveq   #0,d0
.meio:  move.w  d0,-(sp)
        cmpi.w  #4,d0                   ; esquerda: min(u, 4)
        bls.s   .e
        moveq   #4,d0
.e:     move.w  d0,d2
        addi.w  #T_BARRAS+ATR,d2
        move.w  a4,d0
        addi.w  #18,d0
        moveq   #0,d1
        bsr     PoeSpr
        move.w  (sp)+,d0                ; direita: max(u - 4, 0)
        subq.w  #4,d0
        bge.s   .d
        moveq   #0,d0
.d:     move.w  d0,d2
        addi.w  #T_BARRAS+ATR,d2
        move.w  a4,d0
        addi.w  #18,d0
        addq.w  #8,d3
        moveq   #0,d1
        bsr     PoeSpr
        addi.w  #24-8,d3
        addq.w  #1,d4
        cmp.w   d7,d4
        blt     .rosto
        ; cursor: 4 cantos em volta do rosto escolhido
        move.w  (-2,a6),d3
        mulu.w  #24,d3
        add.w   d5,d3
        move.w  #T_CANTO+ATR,d2
        tst.b   (XP_QUEM).w
        beq.s   .cor
        addq.w  #1,d2                   ; P2: canto vermelho
.cor:   moveq   #0,d1
        subq.w  #3,d3
        move.w  a4,d0
        subq.w  #3,d0
        bsr.s   PoeSpr2
        addi.w  #14,d3
        ori.w   #$800,d2
        bsr.s   PoeSpr2
        move.w  a4,d0
        addi.w  #11,d0
        ori.w   #$1000,d2
        bsr.s   PoeSpr2
        subi.w  #14,d3
        andi.w  #$F7FF,d2
        bsr.s   PoeSpr2
        ; para os testes: X-Men sob o cursor
        lea     (XP_LISTA).w,a0
        move.w  (-2,a6),d0
        move.b  (a0,d0.w),(XP_CURSOR).w
        movem.l (sp)+,d0-d7/a0-a4
        rts
PoeSpr2:
        bra     PoeSpr

; ---------------------------------------------------------------------------
; Menu da pausa em 2P: PAUSE, CONTINUE / REMOVE 2P (cima/baixo, START confirma). d7 = quem pausou.
; ---------------------------------------------------------------------------
MenuPausa2P:
        movem.l d0-d7/a0-a4,-(sp)
        link    a6,#-34
        jsr     ($200+JT_SNDPAUSA).l
        jsr     (F_PAUSASPR).l          ; PAUSE em $794 (como o Pause_Check)
        lea     ArteMenu(pc),a0
        move.l  #T_MENU*32,d0
        move.l  #16*32,d1
        bsr     Dma
        lea     ArteSeta(pc),a0
        move.l  #T_SETA*32,d0
        moveq   #32,d1
        bsr     Dma
        lea     (J_SPR).w,a0
        lea     (-32,a6),a1
        moveq   #7,d0
.gh:    move.l  (a0)+,(a1)+
        dbf     d0,.gh
        move.w  d7,-(sp)
        moveq   #8,d7
        bsr     AbreEspaco
        move.w  (sp)+,d7
        clr.b   (XP_MENU).w
        move.b  #2,(XP_ABERTA).w
.laco:  lea     (J_SPR).w,a1
        moveq   #1,d6
        move.w  #$B4,d0                 ; PAUSE (Pause_ShowText)
        moveq   #5,d1
        move.w  #$A794,d2
        move.w  #$100,d3
        bsr     PoeSpr
        moveq   #$D,d1
        move.w  #$A798,d2
        move.w  #$110,d3
        bsr     PoeSpr
        move.w  #128+84,d0              ; CONTINUE
        moveq   #$C,d1
        move.w  #T_MENU+ATR,d2
        move.w  #CENTRO_X-32,d3
        bsr     PoeSpr
        move.w  #T_MENU+4+ATR,d2
        move.w  #CENTRO_X,d3
        bsr     PoeSpr
        move.w  #128+100,d0             ; REMOVE 2P
        move.w  #T_MENU+8+ATR,d2
        move.w  #CENTRO_X-36,d3
        bsr     PoeSpr
        moveq   #4,d1
        move.w  #T_MENU+12+ATR,d2
        move.w  #CENTRO_X-4,d3
        bsr     PoeSpr
        move.w  #T_MENU+14+ATR,d2
        move.w  #CENTRO_X+20,d3
        bsr     PoeSpr
        move.w  #128+84,d0              ; seta
        tst.b   (XP_MENU).w
        beq.s   .s
        move.w  #128+100,d0
.s:     moveq   #0,d1
        move.w  #T_SETA+ATR,d2
        move.w  #CENTRO_X-50,d3
        bsr     PoeSpr
        bsr     QuadroModal
        move.w  (J_PRESSED).w,d5
        or.w    (J_PRESSED-2).w,d5
        moveq   #3,d0                   ; cima ou baixo: alterna
        and.w   d5,d0
        beq.s   .st
        eori.b  #1,(XP_MENU).w
.st:    btst    #7,d5
        beq     .laco
        lea     (J_SPR).w,a0
        lea     (-32,a6),a1
        moveq   #7,d0
.dh:    move.l  (a1)+,(a0)+
        dbf     d0,.dh
        bsr     FechaEspaco
        clr.b   (XP_ABERTA).w
        move.b  #1,(J_HUD).w
        bsr     ConsomePad
        jsr     ($200+JT_SNDVOLTA).l
        clr.b   (J_TICK).w
        tst.b   (XP_MENU).w
        beq.s   .fim
        lea     (J_P1).w,a4             ; REMOVE 2P só com o P1 em campo
        bsr     EmJogo
        beq.s   .fim
        bsr.s   TiraP2
.fim:   unlk    a6
        movem.l (sp)+,d0-d7/a0-a4
        rts

; Tira o P2 do jogo: o X-Men volta ao pool com a vida que tinha.
TiraP2:
        movem.l d0-d1/a0-a1/a4,-(sp)
        bsr     SincPool
        lea     (J_P2).w,a4
        move.b  (J_CHAR+1).w,d1
        bsr     LimpaObjetos
        bsr     TiraDeCampo
        clr.l   (a4)
        clr.w   (4,a4)
        move.b  #$FF,(J_CHAR+1).w
        clr.w   (J_P1VIDA_CENA-2).w
        bclr    #1,(XP_PEND).w
        move.b  #1,(J_HUD).w
        jsr     (F_HUDREDRAW).l         ; o HUD do P2 volta a ser a arte do PRESS START ($FA00)
        movem.l (sp)+,d0-d1/a0-a1/a4
        rts

; ---------------------------------------------------------------------------
; Gancho no Level_FrameLoop ($1FA682, depois do Spr_EndFrame): no lugar do "START -> pausa".
; ---------------------------------------------------------------------------
EntradaMod:
        movem.l d0-d7/a0-a4,-(sp)
        bsr     ModLigado
        bne     .original
        cmpi.w  #2,(J_QFASE).w          ; começo de fase: todos liberados
        bhi.s   .andando
        moveq   #1,d7
.fase:  bsr     ObjJogador
        bsr     LiberaTroca
        dbf     d7,.fase
        clr.w   (XP_SEGURA).w           ; o pedido não passa de uma cena para outra
        clr.b   (XP_JUNTO).w
.andando:
        tst.w   (J_CENA).w              ; Sibéria ligada sem ninguém no controle: como o original
        bne.s   .ligado
        tst.w   (J_INTRO_TEMPO).w
        bne     .original
.ligado:
        bsr     SincPool
        bsr     ContaParado
        ifndef SEM_SAVE
        bsr     SaveTalvez              ; passo 6: a fase que começou grava
        endif
        tst.b   (J_FADE).w
        bne     .fim
        tst.w   (J_FIMCENA).w
        bne     .fim
        cmpi.l  #PAUSA_NORMAL,(J_PAUSA).w
        bne     .fim
        tst.b   (J_HUDLINK).w
        beq     .fim
        ; quem morreu escolhe (se há X-Men livre)
        moveq   #0,d7
.pend:  btst    d7,(XP_PEND).w
        beq.s   .pprox
        bsr     MontaLista
        tst.w   d0
        beq.s   .pprox
        moveq   #2,d6
        bsr     AbreFileira
        tst.b   d6
        bmi     .fim
        bsr     PoeXMen
        bra     .fim
.pprox: addq.b  #1,d7
        cmpi.b  #2,d7
        blt.s   .pend
        ; 2P entra com START
        cmpi.b  #$FF,(J_CHAR+1).w
        bne.s   .jogadores
        moveq   #1,d7
        bsr     PadValido
        beq.s   .jogadores
        btst    #7,(J_PRESSED-1).w
        beq.s   .jogadores
        moveq   #2,d6
        bsr     AbreFileira
        tst.b   d6
        bmi     .fim
        bsr     PoeXMen
        bra     .fim
.jogadores:
        moveq   #0,d7
.jog:   bsr     ObjJogador
        lea     (XP_SEGURA).w,a2
        adda.w  d7,a2
        bsr     EmJogo
        beq.s   .fora
        tst.b   d7
        beq.s   .valido
        bsr     PadValido
        bne.s   .valido
.fora:  clr.b   (a2)                    ; morreu ou saiu: o pedido some
        bclr    d7,(XP_JUNTO).w
        bra     .jprox
.valido:
        bsr     LePad
        move.w  d7,d0
        add.w   d0,d0
        lea     (J_RAW).w,a0
        btst    #6,(a0,d0.w)            ; $4000: controle de 6 botões
        beq.s   .tres
        ; 6 botões: START pausa na hora; Z apertado guarda o pedido, que abre a fileira (soltar confirma) assim que
        ; a troca liberar, enquanto o Z continuar seguro
        btst    #7,d5
        bne     .pausa
        btst    #8,d4
        bne.s   .zseg
        clr.b   (a2)                    ; soltou: cancela
        bclr    d7,(XP_JUNTO).w
        bra     .jprox
.zseg:  bclr    d7,(XP_JUNTO).w         ; pediu com a fileira do outro aberta e ainda segura
        bne.s   .guarda
        btst    #8,d5
        beq.s   .quer
.guarda:
        move.b  #1,(a2)
.quer:  tst.b   (a2)
        beq     .jprox
        bsr     PodeTrocar
        beq     .jprox
        clr.b   (a2)
        moveq   #1,d6
        bra.s   .abre
.tres:  ; 3 botões: START segurado abre a fileira; toque curto pausa ao soltar
        btst    #7,d4
        beq.s   .solto
        btst    #7,d5
        beq.s   .conta
        move.b  #1,(a2)
        bra     .jprox
.conta: move.b  (a2),d0
        beq     .jprox
        cmpi.b  #$FF,d0
        beq     .jprox
        cmpi.b  #SEGURAR_START,d0
        bhs.s   .pede                   ; pedido guardado: espera a troca liberar
        addq.b  #1,d0
        move.b  d0,(a2)
        cmpi.b  #SEGURAR_START,d0
        blo     .jprox
.pede:  bsr     PodeTrocar
        beq     .jprox
        st      (a2)
        moveq   #0,d6
.abre:  bsr     AbreFileira
        tst.b   d6
        bmi     .fim
        lea     (J_CHAR).w,a0
        cmp.b   (a0,d7.w),d6
        beq     .fim
        bsr     PoeXMen
        bra     .fim
.solto: move.b  (a2),d0
        clr.b   (a2)
        tst.b   d0
        beq.s   .jprox
        cmpi.b  #SEGURAR_START,d0       ; toque curto pausa; pedido guardado ou já usado não
        blo.s   .pausa
.jprox: addq.b  #1,d7
        cmpi.b  #2,d7
        blt     .jog
        bra.s   .fim
.pausa: clr.w   (XP_SEGURA).w           ; o pedido não sobrevive à pausa
        clr.b   (XP_JUNTO).w
        cmpi.b  #$FF,(J_CHAR+1).w       ; 2P: menu CONTINUE / REMOVE 2P; 1P: a pausa do jogo
        beq.s   .pausa1
        bsr     MenuPausa2P
        bra.s   .fim
.pausa1:
        ifndef SEM_SAVE
        bsr     PausaSave               ; passo 6: na Sibéria com save, PAUSE + CONTINUE
        bne.s   .fim
        endif
        clr.l   -(sp)
        movea.l (J_PAUSA).w,a0
        jsr     (a0)
        addq.l  #4,sp
.fim:   movem.l (sp)+,d0-d7/a0-a4
        rts
.original:                              ; o trecho coberto
        move.w  (J_PRESSED).w,d0
        or.w    (J_PRESSED-2).w,d0
        btst    #7,d0
        beq.s   .fim
        tst.b   (J_FADE).w
        bne.s   .fim
        tst.w   (J_FIMCENA).w
        bne.s   .fim
        clr.l   -(sp)
        movea.l (J_PAUSA).w,a0
        jsr     (a0)
        addq.l  #4,sp
        bra.s   .fim

; Z = 1 se o controle 2 não está ligado ou lê bobagem (cima+baixo ou esquerda+direita: porta vazia
; em alguns emuladores lê "tudo apertado")
PadValido:
        btst    #7,(J_RAW+2).w          ; $8000: sem controle
        bne.s   .nao
        move.w  (J_HELD-2).w,d0
        moveq   #3,d1
        and.w   d0,d1
        cmpi.w  #3,d1
        beq.s   .nao
        moveq   #$C,d1
        and.w   d0,d1
        cmpi.w  #$C,d1
        beq.s   .nao
        moveq   #1,d0                   ; Z = 0
        rts
.nao:   moveq   #0,d0
        rts

; ---------------------------------------------------------------------------
; Quando a troca libera: ESPERA_PARADO quadros parado no chão, ou logo depois
; de entrar ou trocar, enquanto não agir nem tomar dano. Contador próprio: o CAM_PARADO do wide.asm é da
; câmera (para nas salas travadas e sobrevive a ataques).
; ---------------------------------------------------------------------------
; O jogador d7 (a4) acabou de entrar em campo ou de trocar: liberado.
LiberaTroca:
        movem.l d0/a0,-(sp)
        lea     (XP_PARADO).w,a0
        adda.w  d7,a0
        move.b  #ESPERA_PARADO,(a0)
        move.b  #1,(XP_ENTRA-XP_PARADO,a0)
        move.w  d7,d0
        add.w   d0,d0
        lea     (XP_VIDAANT).w,a0
        move.w  ($68,a4),(a0,d0.w)
        movem.l (sp)+,d0/a0
        rts

; A cada passada da fase (não corre com a fileira nem a pausa abertas), para os dois jogadores.
ContaParado:
        moveq   #1,d7
.cada:  bsr     ObjJogador
        lea     (XP_PARADO).w,a2
        adda.w  d7,a2
        bsr     EmJogo
        beq     .prox
        bsr     LePad
        moveq   #1,d2                   ; quadros desta passada
        tst.b   (J_PASSO2).w
        beq.s   .um
        moveq   #2,d2
.um:    ; dano (o golpe nem sempre tira o jogador do comando)
        move.w  d7,d0
        add.w   d0,d0
        lea     (XP_VIDAANT).w,a0
        move.w  (a0,d0.w),d1
        move.w  ($68,a4),(a0,d0.w)
        cmp.w   ($68,a4),d1
        bgt.s   .agiu
        ; andar, virar, esquivar (direção); atacar, pular, carregar, esquivar (A, B, C, Y apertados)
        move.w  d4,d0
        andi.w  #$000C,d0
        bne.s   .agiu
        move.w  d5,d0
        andi.w  #$0270,d0
        bne.s   .agiu
        tst.b   (XP_ENTRA-XP_PARADO,a2)
        beq.s   .conta
        ; entrou ou trocou agora: cair até o chão e os estados da entrada não gastam a liberação
        btst    #6,d4
        beq.s   .pousou
        add.b   d2,(XP_ENTRA-XP_PARADO,a2) ; A seguro desde a fileira: um toque passa, segurar é carga
        cmpi.b  #TOQUE_A,(XP_ENTRA-XP_PARADO,a2)
        bhi.s   .agiu
        bra.s   .prox
.pousou:
        bsr     Parado
        beq.s   .prox
        clr.b   (XP_ENTRA-XP_PARADO,a2) ; no chão: daqui em diante vale a regra comum, já liberado
        bra.s   .prox
.conta: bsr     Parado
        beq.s   .agiu
        move.b  (a2),d0
        add.b   d2,d0
        cmpi.b  #ESPERA_PARADO,d0
        bls.s   .grava
        moveq   #ESPERA_PARADO,d0
.grava: move.b  d0,(a2)
        bra.s   .prox
.agiu:  clr.b   (a2)
        clr.b   (XP_ENTRA-XP_PARADO,a2)
.prox:  dbf     d7,.cada
        rts

; Z = 0 se o jogador a4 (controle em d4) está parado: no chão (andando ou não com a plataforma), no comando,
; sem deslizar, sem escalar e sem segurar o A.
Parado:
        movem.l d1/a0,-(sp)
        btst    #4,($4,a4)              ; +4 $1000: no ar (queda, pulo, voo do Magneto)
        bne.s   .nao
        btst    #5,($6,a4)              ; +6 $2000: agarrado na parede ou no teto
        bne.s   .nao
        btst    #6,d4
        bne.s   .nao
        tst.w   ($16,a4)                ; velocidade própria (a da plataforma fica nela)
        bne.s   .nao
        move.l  ($5C,a4),d1
        andi.l  #$FFFFFF,d1
        movea.l (a4),a0
        cmp.l   ($A6,a0),d1             ; XPlayer_StateControl (da classe)
        beq.s   .sim
        lea     TabParado(pc),a0
.cada:  cmp.l   (a0)+,d1
        beq.s   .sim
        tst.l   (a0)
        bne.s   .cada
.nao:   moveq   #0,d0
        bra.s   .fim
.sim:   moveq   #1,d0
.fim:   movem.l (sp)+,d1/a0             ; não mexe nos flags
        rts

; estados de quem está no comando, no chão (os do TabLivre do movimento.asm e do TabCamLivre do wide.asm)
TabParado:
        dc.l    $1F3342, $1F33D0        ; andar (o primeiro quadro depois de parar)
        dc.l    $1F39C4, $1F383A        ; parado
        dc.l    $1F37F2, $1F364E, $1F35DC ; agachado
        dc.l    $1F0A48, $1F09D6        ; olhando para cima
        dc.l    $183E1A, $183BAE        ; agachado do Beast
        dc.l    $1B976C, $1B947C        ; da Psylocke
        dc.l    $1979A4, $19777E        ; do Wolverine
        dc.l    0

; Z = 0 se o jogador d7 (a4, controle em d4) pode trocar agora: liberado (ContaParado), parado no chão neste
; quadro, sem piscar e com outro X-Men livre.
; Não troca: o Nightcrawler entre o teleporte e o pouso (só ele tem a vigia que tira da parede: quem
; entrasse ali ficava preso nela), nem quem cai para fora da tela no 2P (+6 $80: a queda trava o eixo
; y da câmera, e só os estados dela, que a troca apagaria, o soltam).
PodeTrocar:
        btst    #7,(7,a4)
        bne.s   .nao
        cmpi.l  #CLASSE_NC,(a4)
        bne.s   .tempo
        cmpi.b  #NC_ARMADA,(NC_VIGIA,a4)
        beq.s   .nao
.tempo:
        lea     (XP_PARADO).w,a0
        cmpi.b  #ESPERA_PARADO,(a0,d7.w)
        blo.s   .nao
        bsr     Parado
        beq.s   .nao
        tst.w   ($6A,a4)                ; piscando (dano, volta); a esquiva também o usa, mas não está parada
        bgt.s   .nao
        bsr     MontaLista
        cmpi.w  #2,d0
        blo.s   .nao
        moveq   #1,d0
        rts
.nao:   moveq   #0,d0
        rts

; ---------------------------------------------------------------------------
; Tira de campo o jogador a4. O XPlayer_Deactivate sozinho não serve para quem vai voltar na mesma
; fase: ele não o tira da lista de carona (+$3B do elevador, +$3C/+$3D dos irmãos), e quem renascia em
; cima do mesmo elevador virava irmão de si mesmo: o Actor_Update do elevador não saía mais do laço
; (jogo congelado). E o Init seguinte cria outro timer (são 30) sem devolver o de antes.
; ---------------------------------------------------------------------------
TiraDeCampo:
        movem.l d0-d1/a0-a1,-(sp)
        cmpi.b  #$FF,($3A,a4)           ; em cima de alguma coisa?
        beq.s   .solto
        move.l  a4,-(sp)
        jsr     ($200+JT_SOLTA).l
        addq.l  #4,sp
.solto: move.l  a4,-(sp)
        movea.l (a4),a0
        movea.l ($46,a0),a1
        jsr     (a1)                    ; Deactivate
        move.l  ($7C,a4),(sp)
        jsr     ($200+JT_TIMERFREE).l   ; aceita 0
        addq.l  #4,sp
        clr.l   ($7C,a4)
        movem.l (sp)+,d0-d1/a0-a1
        rts

MorteSolta:                             ; $1F0444: move.l a4,-(a7) / Deactivate(a4), 10 bytes
        move.l  a4,-(sp)                ; o argumento fica na pilha, como no original
        bsr.s   TiraDeCampo
        jmp     ($1F044E).l

; ---------------------------------------------------------------------------
; XPlayer_DeathDone ($1F046E, a4 = quem morreu, d0 = o parceiro): o X-Men sai do pool; se há
; X-Men livre, quem morreu escolhe na próxima passada; se o parceiro está vivo, espera; senão
; morreram todos: a cena acaba como no original e o Game_SceneLoop a recomeça.
; ---------------------------------------------------------------------------
MorteFim:
        movea.l d0,a3
        bsr     ModLigado
        beq.s   .mod
        move.w  (4,a3),d0
        jmp     ($1F0474).l
.mod:   movem.l d1-d2/d7/a0,-(sp)
        moveq   #0,d7
        lea     (J_P1).w,a0
        cmpa.l  a0,a4
        beq.s   .p1
        moveq   #1,d7
.p1:    lea     (J_CHAR).w,a0
        moveq   #0,d1
        move.b  (a0,d7.w),d1
        cmpi.b  #6,d1
        bhi.s   .marca
        lea     (XP_VIDA).w,a0
        move.w  d1,d2
        add.w   d2,d2
        clr.w   (a0,d2.w)
        addq.b  #1,(XP_NMORTES).w
        lea     (XP_ORDEM).w,a0
        move.b  (XP_NMORTES).w,(a0,d1.w)
.marca: bset    d7,(XP_PEND).w
        bsr     MontaLista
        tst.w   d0
        bne.s   .fim                    ; escolhe na próxima passada
        move.w  (4,a3),d0               ; parceiro em campo? espera (o DNA cheio pode reviver alguém)
        andi.w  #$C000,d0
        cmpi.w  #$8000,d0
        beq.s   .fim
        move.b  #1,(XP_REINICIA).w
        pea     ($78).w
        jsr     ($200+JT_ENDAFTER).l    ; Scene_EndAfter(120), como o original
        addq.l  #4,sp
.fim:   movem.l (sp)+,d1-d2/d7/a0
        jmp     ($1F0494).l

; ---------------------------------------------------------------------------
; Game_SceneLoop $005D2C, depois de cada cena: pool cheio (passou de fase ou morreram todos).
; Morreram todos: a mesma cena de novo, sem gastar vida nem ir à seleção.
; ---------------------------------------------------------------------------
FimCena:
        bsr     ModLigado
        bne.s   .orig
        movem.l d0-d1/d7/a0/a4,-(sp)
        bsr     FaseFalhou
        bsr     EnchePool
        moveq   #1,d7
.cada:  bsr     ObjJogador
        lea     (J_CHAR).w,a0
        moveq   #0,d1
        move.b  (a0,d7.w),d1
        cmpi.b  #6,d1
        bhi.s   .prox
        add.w   d1,d1
        lea     (XP_VIDA).w,a0
        move.w  (a0,d1.w),d0
        move.w  d0,($68,a4)             ; o Game_SceneLoop copia para g_P1Health/g_P2Health
        lea     (J_P1VIDA_CENA).w,a0
        move.w  d7,d1
        add.w   d1,d1
        suba.w  d1,a0
        move.w  d0,(a0)
.prox:  dbf     d7,.cada
        tst.b   (XP_REINICIA).w
        movem.l (sp)+,d0-d1/d7/a0/a4
        beq.s   .orig
        clr.b   (XP_REINICIA).w
        addq.l  #4,sp
        jmp     ($005F10).l             ; mesma cena (g_SceneIndex não muda)
.orig:  moveq   #-1,d0                  ; o coberto (o beq seguinte usa estas flags)
        cmp.b   (J_CHAR).w,d0
        rts

; Fases que o próprio jogo encerra matando todos (cena 7: acabou a contagem da fuga; cena 37: o
; elevador chegou ao fundo): no original a morte as recomeça; aqui ainda havia X-Men no pool e o laço
; de cenas passava à fase seguinte. Só vale a derrota do jogo (contagem em 0, elevador abaixo do fundo)
; com ninguém vivo em campo: quem vence e morre nos segundos até a cena acabar continua tendo vencido.
FaseFalhou:
        cmpi.w  #7,(J_CENA).w
        bne.s   .sobe
        tst.w   ($FFC6FE).w             ; g_SceneVar3B02: a contagem da fuga
        bne.s   .fim
        bra.s   .ve
.sobe:  cmpi.w  #37,(J_CENA).w
        bne.s   .fim
        movea.l ($FFC63C).w,a0          ; g_Elevator: +4 (long) = altura, negativa = bateu no fundo
        tst.l   (4,a0)
        bpl.s   .fim
.ve:    moveq   #1,d7
.cada:  bsr     ObjJogador
        move.w  (4,a4),d0
        andi.w  #$C000,d0
        cmpi.w  #$8000,d0
        bne.s   .prox
        tst.w   ($68,a4)
        bgt.s   .fim
.prox:  dbf     d7,.cada
        move.b  #1,(XP_REINICIA).w
.fim:   rts

; Level_FrameLoop $1FA39A: o original pisca PRESS START no lugar do HUD do P2 (16/16 quadros) só na
; abertura da Sibéria (g_SiberiaIntro) e nas demos. Com o mod vale sempre que o P2 está fora: o mesmo
; texto, no mesmo lugar e no mesmo ritmo, só que não some (decisão de 14/12).
MostraPress:
        bsr     ModLigado
        bne.s   .orig
        cmpi.b  #$FF,(J_CHAR+1).w
        bne.s   .nao
        jmp     ($1FA3A0).l             ; controle 2 ligado? pisca (bit 4 do g_FrameCounter)
.nao:   jmp     ($1FA43A).l
.orig:  tst.b   ($FFC646).w             ; o coberto: tst.b g_SiberiaIntro(a5); beq.s loc_1FA3A8
        beq.s   .demo
        jmp     ($1FA3A0).l
.demo:  jmp     ($1FA3A8).l

; PlayerSelect_Run ($0656B0): sem seleção, cada jogador segue com o seu X-Men
SemSelecao:
        bsr     ModLigado
        bne.s   .orig
        rts
.orig:  link    a6,#-$86
        movem.l d4-d7/a3-a4,-(sp)
        jmp     ($0656B8).l

; PlayerSelect_RunScene ($066F44): as cenas 3, 5, 10... entre fases são só a tela Cerebro com a seleção, sem
; texto (g_SceneVar3B14 = 0). Com o mod ligado e sem cena a retomar (seleção pós-morte), não carrega a tela:
; faz só o que o Cerebro_Run deixa para a fase seguinte (índice do X-Men de cada jogador, +4 zerado, vida da
; cena nos objetos) e volta; o laço de cenas soma 1 e carrega a fase. As telas Cerebro de mundo (briefing)
; não passam por aqui.
PulaSelecao:
        bsr     ModLigado
        bne.s   .orig
        tst.w   (J_RETOMA).w
        bge.s   .orig
        bra.s   PulaCerebro
.orig:  link    a6,#0
        clr.w   ($200-$3B0C).w
        jmp     ($066F4C).l

; CerebroClone_RunScene ($066F28, cena 38): a tela Cerebro do Clone também é só a seleção (roteiro 0).
PulaClone:
        bsr     ModLigado
        beq.s   PulaCerebro
        link    a6,#0
        clr.w   ($200-$3B0C).w
        jmp     ($066F30).l

; O que o Cerebro_Run deixa para a fase seguinte, sem carregar a tela.
PulaCerebro:
        movem.l d0-d1/a0-a1,-(sp)
        jsr     ($200+JT_SNDSTOP).l     ; Snd_StopAll (o Cerebro_Run para o som no começo)
        clr.b   (J_CENAFIXA).w
        moveq   #-1,d0
        tst.w   (J_P1VIDA_CENA).w
        beq.s   .p2
        move.l  (J_P1).w,-(sp)
        jsr     ($200+JT_CHARIDX).l     ; Player_CharIndexOf
        addq.l  #4,sp
.p2:    move.b  d0,(J_CHAR).w
        moveq   #-1,d0
        tst.w   (J_P2VIDA_CENA).w
        beq.s   .p2b
        move.l  (J_P2).w,-(sp)
        jsr     ($200+JT_CHARIDX).l
        addq.l  #4,sp
.p2b:   move.b  d0,(J_CHAR+1).w
        clr.w   (J_P1+4).w
        clr.w   (J_P2+4).w
        move.w  (J_P1VIDA_CENA).w,(J_P1+$68).w
        move.w  (J_P2VIDA_CENA).w,(J_P2+$68).w
        addq.w  #1,(XP_PULADAS).w
        movem.l (sp)+,d0-d1/a0-a1
        rts

; Game_ResetPlayers ($005C7C): jogo novo, pool cheio
JogoNovo:
        move.w  #XP_OK,(XP_MAGICO).w
        clr.w   (XP_VIDA).w             ; EnchePool sobe tudo para VIDA_FASE
        movem.l d0/a0,-(sp)
        lea     (XP_VIDA).w,a0
        moveq   #6,d0
.z:     clr.w   (a0)+
        dbf     d0,.z
        movem.l (sp)+,d0/a0
        bsr     EnchePool
        clr.b   (XP_REINICIA).w
        clr.b   (XP_DEMO).w             ; o boot e o fim de cada demo passam aqui
        clr.b   (XP_ABERTA).w
        clr.l   (XP_PARADO).w           ; e XP_ENTRA: o começo da fase libera
        clr.l   (XP_VIDAANT).w
        clr.w   (XP_SEGURA).w
        ; o corpo do Game_ResetPlayers (curto; refeito aqui para escolher a cena no fim)
        clr.w   (J_P1VIDA_CENA).w
        move.b  #$FF,(J_CHAR).w
        clr.l   (J_P1).w
        clr.w   (J_P1+4).w
        move.w  #9,(J_P1VIDAS).w
        clr.w   (J_P1VIDA_CENA-2).w
        move.b  #$FF,(J_CHAR+1).w
        clr.l   (J_P2).w
        clr.w   (J_P2+4).w
        move.w  #9,(J_P1VIDAS-2).w
        moveq   #0,d1
        move.b  (J_SCNSIBERIA).w,d1     ; o boot abre direto na Sibéria, como o original (passo 6)
        move.w  d1,(J_CENA).w
        move.b  #1,(J_CENAFIXA).w
        ifndef SEM_SAVE
        bsr     SaveJogoNovo
        endif
        rts

; Sorteio da Sibéria (NOTAS: "Sorteio da Sibéria"). O original sorteia com o contador da VDP num ponto
; fixo do boot: no emulador sai sempre o mesmo X-Men para a mesma ROM, núcleo e CPU Speed. O X-Men
; tem de nascer já sorteado, sem troca na tela. Gancho em SiberiaB1_InstallHooks $0FD64E (P1 ausente).
; Passo 6: a semente ganha um número da SRAM que muda a cada vez (SementeSram, save.asm); pelo título
; (ProgressFlags bit 1: já houve START) ganha também o VBlank, que depende de quando o START veio.
NascerP1:
        move.l  d0,-(sp)                ; o coberto: argumento do Rand_Seed (o addq.w #4,a7 seguinte tira)
        bsr     ModLigado
        bne.s   .sorteia
        ifndef SEM_SAVE
        bsr     SementeSram
        add.l   d0,(sp)
        endif
        btst    #1,(J_PROGRESSO+1).w
        beq.s   .sorteia
        move.l  (J_VBLANK).w,d0
        add.l   d0,(sp)
.sorteia:
        jsr     ($200+JT_SEED).l        ; Rand_Seed
        jsr     ($200+JT_P1VIDA).l      ; Player1_StartLife
        jmp     ($0FD658).l

; DNA de vida cheia (passo 2, DnaCheio): sem vidas, revive o X-Men que morreu primeiro, com
; VIDA_REVIVE. Sem mortos, só a cura (a vida cheia de quem pegou).
DnaRevive:
        movem.l d0-d3/a0,-(sp)
        lea     (XP_ORDEM).w,a0
        moveq   #-1,d2                  ; quem
        move.w  #$100,d3                ; menor ordem
        moveq   #0,d0
.c:     moveq   #0,d1
        move.b  (a0,d0.w),d1
        beq.s   .p
        cmp.w   d3,d1
        bhs.s   .p
        move.w  d1,d3
        move.w  d0,d2
.p:     addq.w  #1,d0
        cmpi.w  #7,d0
        blt.s   .c
        tst.w   d2
        bmi.s   .fim
        clr.b   (a0,d2.w)
        add.w   d2,d2
        lea     (XP_VIDA).w,a0
        move.w  #VIDA_REVIVE,(a0,d2.w)
.fim:   movem.l (sp)+,d0-d3/a0
        rts

        align   2
        include "rostos.inc"
        fimnovo

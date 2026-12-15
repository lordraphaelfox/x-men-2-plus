; X-Men 2 Plus - passo 6: save em SRAM (um slot) e semente do sorteio da Sibéria.
; Incluído pelo main.asm depois do troca.asm (usa as rotinas dele). Ver NOTAS.md, "Save do passo 6".
;
; - O jogo abre direto na Sibéria, como o original. O X-Men nasce já sorteado: a semente do sorteio
;   ganha um número guardado na SRAM, que a cada vez é lido, misturado (xorshift32) e gravado de volta.
; - Um slot só. Cada fase que começa depois da Sibéria grava: cena, X-Men de cada jogador e Magneto
;   liberado. Terminar a Sibéria sem carregar é jogo novo (a próxima fase grava por cima).
; - Pausa na Sibéria em 1P, com save: PAUSE e, embaixo, só a palavra CONTINUE (na v0.4 havia rosto e
;   número da fase; em teste, o jogador leu o número como vidas). A, B ou C continuam de onde parou; START sai da
;   pausa, como sempre.
;
; SRAM em $300000: a ROM expandida passa de 2 MiB e ocupa o endereço usual ($200000).

SR_BASE         equ     $300000
SR_MAGICO       equ     $584D3253       ; "XM2S"
SR_SEMENTE      equ     SR_BASE+4       ; long: semente do sorteio
SR_REG          equ     SR_BASE+$10     ; o registro do save
REG_MAG         equ     $5853
; registro
R_MAG           equ     0               ; .w REG_MAG
R_CENA          equ     2               ; .w g_SceneIndex da fase
R_P1            equ     4               ; .b X-Men do P1 (0-6)
R_P2            equ     5               ; .b X-Men do P2 (0-6, $FF = 1P)
R_MAGNETO       equ     6               ; .b 1 = Magneto liberado (cena >= 18; a regra do jogo é pela cena)
R_SOMA          equ     8               ; .w soma das 4 palavras anteriores + $5A5A
R_TAM           equ     10

; RAM do mod (depois do pool do passo 5; o passo 4 começa em $FFFF00)
SV_ULTCENA      equ     $FFFEB4         ; word: última cena gravada ($FFFF = nenhuma neste jogo)
SV_ABERTO       equ     $FFFEB6         ; byte: 1 = menu CONTINUE aberto (testes)
SV_CARREGOU     equ     $FFFEB7         ; byte: 1 = o CONTINUE carregou (testes; zera no jogo novo)
SV_GRAVOU       equ     $FFFEB8         ; word: gravações feitas desde o boot (testes)
SV_FIMRAM       equ     $FFFEBA

J_VDPREG1       equ     $FFE4B8         ; g_VdpReg1: palavra de comando do reg. 1 ($40 = tela ligada)
T_CONT          equ     $7BC            ; CONTINUE (8 tiles da ArteMenu)
T_SETA2         equ     $7C4
MENU_Y          equ     128+84          ; linha do CONTINUE (a do menu da pausa 2P)

        remendo $1B0, 12                ; header: SRAM de 64 KiB, 16 bits, em $300000
        dc.b    "RA",$E0,$20
        dc.l    SR_BASE, SR_BASE+$FFFF
        fimremendo

        novo
; SRAM nova (sem o mágico): zera o cabeçalho e o registro.
GaranteSram:
        cmpi.l  #SR_MAGICO,(SR_BASE).l
        beq.s   .ok
        move.l  a0,-(sp)
        lea     (SR_BASE).l,a0
        rept    8
        clr.l   (a0)+
        endm
        move.l  #SR_MAGICO,(SR_BASE).l
        movea.l (sp)+,a0
.ok:    rts

; Semente: lê, mistura e grava de volta. d0 = palavra para somar à semente do jogo.
SementeSram:
        movem.l d1-d2/a0,-(sp)
        bsr.s   GaranteSram
        lea     (SR_SEMENTE).l,a0
        move.l  (a0),d0
        bne.s   .x
        move.l  #$2545F491,d0           ; o xorshift não sai do zero
.x:     move.l  d0,d1                   ; xorshift32 (13, 17, 5)
        moveq   #13,d2
        lsl.l   d2,d1
        eor.l   d1,d0
        move.l  d0,d1
        moveq   #17,d2
        lsr.l   d2,d1
        eor.l   d1,d0
        move.l  d0,d1
        lsl.l   #5,d1
        eor.l   d1,d0
        move.l  d0,(a0)
        move.l  d0,d1                   ; o Rand_Seed usa só a palavra baixa: dobra a alta nela
        swap    d1
        eor.w   d1,d0
        movem.l (sp)+,d1-d2/a0
        rts

; d0 = cena -> d1 = número da fase (1-23), N = 1 se a cena não é fase
NumFase:
        movem.l d0/a0,-(sp)
        lea     CenasFase(pc),a0
        moveq   #1,d1
.c:     cmp.b   (a0)+,d0
        beq.s   .ok
        addq.w  #1,d1
        cmpi.w  #24,d1
        blt.s   .c
        moveq   #-1,d1
.ok:    movem.l (sp)+,d0/a0
        tst.w   d1
        rts
CenasFase:
        dc.b    0,2,4,6,7,9,11,13,15,17,19,21,23,25,27,29,31,33,35,37,39,41,43
        align   2

; Soma do registro a0 -> d0
SomaReg:
        moveq   #0,d0
        add.w   (a0),d0
        add.w   (2,a0),d0
        add.w   (4,a0),d0
        add.w   (6,a0),d0
        addi.w  #$5A5A,d0
        rts

; Save válido? Z = 0 (NE) se sim; a0 = registro.
SaveValido:
        movem.l d0-d1,-(sp)
        lea     (SR_REG).l,a0
        cmpi.l  #SR_MAGICO,(SR_BASE).l
        bne.s   .nao
        cmpi.w  #REG_MAG,(R_MAG,a0)
        bne.s   .nao
        move.w  (R_CENA,a0),d0
        beq.s   .nao                    ; a Sibéria não se grava
        bsr.s   NumFase
        bmi.s   .nao
        move.b  (R_P1,a0),d0
        cmpi.b  #6,d0
        bhi.s   .nao
        move.b  (R_P2,a0),d1
        cmpi.b  #$FF,d1
        beq.s   .soma
        cmpi.b  #6,d1
        bhi.s   .nao
        cmp.b   d0,d1
        beq.s   .nao
.soma:  bsr.s   SomaReg
        cmp.w   (R_SOMA,a0),d0
        bne.s   .nao
        movem.l (sp)+,d0-d1
        moveq   #1,d0                   ; NE (d0 não importa a quem chama)
        rts
.nao:   movem.l (sp)+,d0-d1
        moveq   #0,d0                   ; EQ
        rts

; Jogo novo (Game_ResetPlayers, troca.asm JogoNovo)
SaveJogoNovo:
        move.w  #$FFFF,(SV_ULTCENA).w
        clr.w   (SV_ABERTO).w           ; e SV_CARREGOU
        rts

; A cada passada do laço da fase, com o mod ligado: a fase que começou grava (uma vez por cena).
SaveTalvez:
        movem.l d0-d1/a0,-(sp)
        ; (demonstrações já ficam de fora pelo ModLigado; a Sibéria sem botão acaba no logo, não na
        ; fase seguinte. O bit 1 do g_ProgressFlags não serve: no boot direto ele nunca liga.)
        move.w  (J_CENA).w,d0
        beq.s   .fim                    ; Sibéria: não grava (continuar nela = jogo novo)
        cmp.w   (SV_ULTCENA).w,d0
        beq.s   .fim
        bsr     NumFase
        bmi.s   .fim
        move.b  (J_CHAR).w,d1
        cmpi.b  #6,d1
        bhi.s   .fim
        move.w  d0,(SV_ULTCENA).w
        bsr     GaranteSram
        lea     (SR_REG).l,a0
        clr.w   (R_MAG,a0)              ; inválido até terminar
        move.w  d0,(R_CENA,a0)
        move.b  d1,(R_P1,a0)
        move.b  (J_CHAR+1).w,d1
        cmpi.b  #6,d1
        bls.s   .p2
        moveq   #-1,d1
.p2:    move.b  d1,(R_P2,a0)
        cmpi.w  #MAGNETO_DESDE,d0
        shs     d1
        neg.b   d1
        move.b  d1,(R_MAGNETO,a0)
        clr.b   (7,a0)
        move.w  #REG_MAG,(R_MAG,a0)
        bsr     SomaReg
        move.w  d0,(R_SOMA,a0)
        addq.w  #1,(SV_GRAVOU).w
.fim:   movem.l (sp)+,d0-d1/a0
        rts

; Pausa de 1P (EntradaMod). Na Sibéria, com save: menu CONTINUE e Z = 0 (NE); senão Z = 1 e o
; EntradaMod faz a pausa do jogo.
PausaSave:
        tst.w   (J_CENA).w
        bne.s   .nao
        bsr     SaveValido
        beq.s   .nao
        bsr.s   MenuContinue
        moveq   #1,d0
        rts
.nao:   moveq   #0,d0
        rts

; Menu da pausa na Sibéria: PAUSE e seta + CONTINUE (só a palavra: o número parecia vidas, v0.4).
MenuContinue:
        movem.l d0-d7/a0-a4,-(sp)
        link    a6,#-32                 ; HUD guardado
        jsr     ($200+JT_SNDPAUSA).l
        jsr     (F_PAUSASPR).l          ; PAUSE em $794 (como o Pause_Check)
        lea     ArteMenu(pc),a0
        move.l  #T_CONT*32,d0
        move.l  #8*32,d1
        bsr     Dma
        lea     ArteSeta(pc),a0
        move.l  #T_SETA2*32,d0
        moveq   #32,d1
        bsr     Dma
        lea     (SR_REG).l,a2
        lea     (J_SPR).w,a0
        lea     (-32,a6),a1
        moveq   #7,d0
.gh:    move.l  (a0)+,(a1)+
        dbf     d0,.gh
        moveq   #5,d7
        bsr     AbreEspaco
        move.b  #1,(SV_ABERTO).w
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
        move.w  #MENU_Y,d0              ; seta
        moveq   #0,d1
        move.w  #T_SETA2+ATR,d2
        move.w  #CENTRO_X-50,d3
        bsr     PoeSpr
        moveq   #$C,d1                  ; CONTINUE
        move.w  #T_CONT+ATR,d2
        move.w  #CENTRO_X-36,d3
        bsr     PoeSpr
        move.w  #T_CONT+4+ATR,d2
        move.w  #CENTRO_X-4,d3
        bsr     PoeSpr
        bsr     QuadroModal
        move.w  (J_PRESSED).w,d5
        btst    #7,d5
        bne.s   .volta
        andi.w  #$70,d5                 ; A, B ou C
        beq     .laco
        ; continuar: tela desligada até a fase gravada carregar (a troca do X-Men não aparece)
        move    sr,-(sp)
        move    #$2700,sr
        andi.w  #$FFBF,(J_VDPREG1).w
        move.w  (J_VDPREG1).w,($C00004).l
        move    (sp)+,sr
        clr.b   (SV_ABERTO).w
        moveq   #0,d7
        moveq   #0,d6
        move.b  (R_P1,a2),d6
        cmp.b   (J_CHAR).w,d6
        beq.s   .p2
        bsr     PoeXMen
.p2:    moveq   #1,d7
        move.b  (R_P2,a2),d6
        cmpi.b  #6,d6
        bhi.s   .cena
        bsr     PoeXMen
.cena:  move.w  (R_CENA,a2),(J_CENA).w
        move.b  #1,(J_CENAFIXA).w
        move.w  #1,(J_FIMCENA).w
        move.b  #1,(SV_CARREGOU).w
        bra.s   .sai
.volta: lea     (J_SPR).w,a0
        lea     (-32,a6),a1
        moveq   #7,d0
.dh:    move.l  (a1)+,(a0)+
        dbf     d0,.dh
        bsr     FechaEspaco
        clr.b   (SV_ABERTO).w
.sai:   move.b  #1,(J_HUD).w
        bsr     ConsomePad
        jsr     ($200+JT_SNDVOLTA).l
        clr.b   (J_TICK).w
        unlk    a6
        movem.l (sp)+,d0-d7/a0-a4
        rts
        fimnovo

; ---------------------------------------------------------------------------
; Passo 7: movimento estilo Dead Cells
; ---------------------------------------------------------------------------
; Incluído pelo main.asm (`SEM_MOVIMENTO` monta sem ele). Regras em "Movimento do passo 7"; endereços e
; medições no NOTAS.md ("Movimento do passo 7"). Nomes da xmen2disasm (crabsmack, MIT).
;
; Um gancho só por quadro de cada jogador (`Movimento`, em XPlayer_Update logo antes de o estado +$5C rodar),
; mais o estado novo do dash (`EstadoDash`) e dados dos registros dos personagens:
; - coyote time: alguns quadros depois de sair da beirada andando, C ainda dá o pulo do chão (vtable +$82);
; - buffer: C apertado no ar pouco antes de pousar vira pulo ao pousar (liga o C no latch do controle);
; - pulo variável: soltar C subindo corta a velocidade vertical (o original só trocava a gravidade);
; - dash: estado próprio, velocidade fixa na horizontal, invencível pelo contador do jogo (+$6A, o mesmo
;   que o TakeDamage confere), recarga depois do fim. Y no controle de 6 botões, toque duplo na direção
;   no de 3 (o núcleo diz qual é: bit $4000 da leitura crua);
; - ataque cancelável: um ataque de B que começou num estado livre volta ao controle com C (pulo) ou
;   com a direção segura (andar), depois de um mínimo de quadros;
; - aceleração: andar chega à velocidade máxima em ~3 quadros (registro +$1E), vira na hora no chão,
;   no ar todos viram como o Beast (registro +$14 = +$12) e freiam mais rápido sem direção.
; Fora das demonstrações (a entrada delas é gravada para a física original).

; Configuração (sensação). Cada MOV_* = 0 desliga a mecânica.
MOV_COYOTE      equ     6               ; quadros depois de sair da beirada em que C ainda pula (0 = desliga)
MOV_BUFFER      equ     8               ; quadros antes de pousar em que C no ar vira pulo ao pousar (0 = desliga)
MOV_CORTE       equ     1               ; pulo variável: soltar C subindo corta o pulo
PULO_CORTE      equ     $60             ; ao soltar C subindo: vy = vy * PULO_CORTE / 256 ($60 = 37,5%)
CORTE_JANELA    equ     8               ; só corta se C soltou nos primeiros N quadros de subida (toque curto);
                                        ; soltar depois é o pulo do original (v0.5 cortava sempre: pulo baixo)
MOV_DASH        equ     1               ; dash/esquiva
DASH_VEL        equ     $600            ; velocidade do dash (1/256 px por quadro: 6 px/quadro)
DASH_QUADROS    equ     12              ; duração (12 x 6 = 72 px)
DASH_INVUL      equ     14              ; quadros de invencibilidade (+$6A do jogo; não pisca)
DASH_RECARGA    equ     30              ; quadros depois do fim do dash até poder de novo (0,5 s)
TOQUE_JANELA    equ     12              ; toque duplo: o segundo toque vale até N quadros depois do primeiro
DASH_TOQUE_6B   equ     0               ; 1 = toque duplo também no controle de 6 botões (além do Y)
DASH_Y_TRAS     equ     1               ; 1 = Y é esquiva para trás (continua olhando para a frente, quadro de fim
                                        ;     de pulo, para no fim); 0 = Y é dash para onde olha/aponta, correndo
MOV_CANCELA     equ     1               ; ataque cancelável em pulo ou andar
ATQ_PULO_MIN    equ     4               ; quadros de ataque antes de C cancelar (pulo, ou pulo duplo no ar)
ATQ_ANDAR_MIN   equ     12              ; quadros de ataque antes de a direção segura cancelar (andar)
ATQ_MAX         equ     60              ; depois disso o estado não livre não é mais tratado como ataque
MOV_ACEL        equ     1               ; aceleração rápida, virada na hora, sem a inércia original
ACEL_ANDAR      equ     300             ; registro +$1E (aceleração do andar); original 80 em todos
MOV_DUPLO_LIVRE equ     1               ; pulo duplo a qualquer momento no ar (um por pulo, como no original)
AR_FREIO        equ     $7F             ; freio no ar sem direção por quadro (moveq; máx. $7F); original $40

; RAM do mod: $FFFEC0-$FFFEDF, um bloco de $10 por jogador (P1, P2). Livre depois do save ($FFFEBA).
MV_BASE         equ     $FFFEC0
MV_COY          equ     0               ; b: quadros de coyote que restam
MV_BUF          equ     1               ; b: quadros de buffer que restam
MV_BUFDJ        equ     2               ; b: +$90 bit 4 (pulo duplo usado) quando o C do buffer foi apertado
MV_DASH         equ     3               ; b: quadros de dash que restam
MV_REC          equ     4               ; b: recarga que resta
MV_DDIR         equ     5               ; b: bit 0 dash 0 = direita, 1 = esquerda; bit 1 = esquiva para trás
MV_TOQD         equ     6               ; b: direção do último toque (4 esq., 8 dir., 0 nenhum)
MV_TOQT         equ     7               ; b: quadros desde o último toque (satura em 255)
MV_ATQ          equ     8               ; b: 1 = ataque de B em andamento (cancelável)
MV_ATQT         equ     9               ; b: quadros desde o começo do ataque (satura)
MV_PEND         equ     $A              ; b: 1 = B no latch num estado livre (o ataque começa agora)
MV_DAR          equ     $B              ; b: 1 = o dash começou no ar (sem gravidade)
MV_CANC         equ     $C              ; b: cancelamentos (testes)
MV_NCOY         equ     $D              ; b: pulos de coyote (testes)
MV_NDASH        equ     $E              ; w: dashes (testes)
MV_TAM          equ     $10
MV_MAGICO       equ     $FFFEE0         ; w: MV_OK = blocos já zerados desde o boot
MV_OK           equ     $4D56
MV_NBUF         equ     $FFFEE2         ; w: pulos do buffer (testes)

; Jogo
MJ_HELD         equ     $FFC7CA         ; g_Pad1Held (P2 = -2)
MJ_PRESSED      equ     $FFC7DA         ; g_Pad1Pressed
MJ_RELEASED     equ     $FFC7D6         ; g_Pad1Released
MJ_LATCH        equ     $FFC7D2         ; g_Pad1Latch (apertado e ainda seguro; o jogo limpa ao usar)
MJ_RAW          equ     $FFFA58         ; g_Pad1Raw (P2 = +2): $4000 6 botões, $8000 sem controle
MJ_PASSO2       equ     $FFC922         ; g_TwoPlayerStep
MJ_DEMO         equ     $FFC7E6         ; g_DemoActive
        ifdef SEM_TROCA
MJ_MUDO         equ     $FFE954         ; g_SndMute (demos; sem o troca.asm)
        else
MJ_MUDO         equ     $FFFEE6         ; XP_DEMO do troca.asm (o g_SndMute também liga na abertura da AvalonB1)
        endif
MJ_QFASE        equ     $FFC7DC         ; contador do laço da fase (zera ao carregar)
B_C             equ     $20
B_B             equ     $10
B_A             equ     $40
B_Y             equ     $200
B_ESQ           equ     4
B_DIR           equ     8
CLASSE_MAGNETO  equ     $11379A

; Estados livres (o jogador comanda): controle, andar, parado, agachado, olhar, pulo duplo
ST_WALKINI      equ     $1F3342         ; XPlayer_Walk (fica no +$5C por 1 quadro)
ST_WALK         equ     $1F33D0         ; XPlayer_StateWalk
ST_STANDINI     equ     $1F39C4         ; XPlayer_Stand
ST_STAND        equ     $1F383A         ; XPlayer_StateStand
ST_CROUCHINI    equ     $1F37F2         ; XPlayer_Crouch
ST_CROUCH       equ     $1F364E         ; XPlayer_StateCrouch
ST_CROUCHLOOK   equ     $1F35DC         ; XPlayer_StateCrouchLook
ST_LOOKUP       equ     $1F09D6         ; XPlayer_StateLookUp
ST_DOUBLEJ      equ     $1F2972         ; XPlayer_StateDoubleJump
ST_HARDLAND     equ     $1F31F0         ; XPlayer_StateHardLanding (o buffer sai dela)
ST_HARDLAND_CYC equ     $1E3278         ; Cyclops_StateHardLanding
ST_HARDLAND_GAM equ     $1D04C4         ; Gambit_StateHardLanding
F_SETWALKANIM   equ     $1F32D0        ; XPlayer_SetWalkAnim(jogador, parado, correndo)

; ---------------------------------------------------------------------------
; Ganchos e dados
; ---------------------------------------------------------------------------
        hook    $1F173A, Movimento, 12  ; XPlayer_Update: tst.w $6A / bgt / andi.w #$FFBF,$6 (antes do estado)

        if      MOV_DUPLO_LIVRE
; XPlayer_CanDoubleJump ($1F293A) só aceita registro+$4E < vy < registro+$50 (Nightcrawler -1536..0, Psylocke e
; Wolverine -1024..768). Janela aberta: qualquer vy. O bit 4 de +$90 (pulo duplo usado) segue valendo.
        irp     reg,$1A6180,$1B9002,$1964F4
        remendo reg+$4E, 4
        dc.w    -$8000, $7FFF
        fimremendo
        endm
        endif

        if      MOV_ACEL
; andar: +$1E de cada registro (Beast, Cyclops, Gambit, Nightcrawler, Psylocke, Wolverine, Magneto)
        irp     reg,$182A16,$1E2A52,$1CEE64,$1A6180,$1B9002,$1964F4,$1CD99C
        remendo reg+$1E, 2
        dc.w    ACEL_ANDAR
        fimremendo
        endm
; no ar: aceleração = velocidade máxima (+$14 = +$12), como Beast, Cyclops, Gambit e Wolverine já têm
        remendo $1A6180+$14, 2          ; Nightcrawler: 128 -> 668
        dc.w    668
        fimremendo
        remendo $1B9002+$14, 2          ; Psylocke: 128 -> 578
        dc.w    578
        fimremendo
        remendo $1CD99C+$14, 2          ; Magneto: 200 -> 650
        dc.w    650
        fimremendo
; XPlayer_AirSteer sem direção: freio por quadro (moveq #$40,d1, deslocado pelo passo duplo)
        remendo $1F24A2, 2
        moveq   #AR_FREIO,d1
        fimremendo
        remendo $1F24C0, 2
        moveq   #AR_FREIO,d1
        fimremendo
        endif

        novo
; ---------------------------------------------------------------------------
; Movimento(a4 = jogador; d7 = passo 1/2 do XPlayer_Update, intocado)
; ---------------------------------------------------------------------------
Movimento:
        tst.w   ($6A,a4)                ; refaz o que o gancho cobriu
        bgt.s   .inv
        andi.w  #$FFBF,($6,a4)
.inv:
        tst.b   (MJ_DEMO).w
        bne.s   .fora
        tst.b   (MJ_MUDO).w
        bne.s   .fora
        movem.l d0-d6/a0-a3,-(sp)
        bsr     MvBloco                 ; a3 = bloco do jogador, d6 = jogador (0/1)
        bsr     MvQuadro
        movem.l (sp)+,d0-d6/a0-a3
.fora:  rts

; a3 = bloco do jogador a4, d6 = 0/1. Zera os blocos no boot e o do jogador no começo de cada fase.
MvBloco:
        moveq   #0,d6
        move.b  ($9D,a4),d6
        andi.w  #1,d6
        lea     (MV_BASE).w,a3
        move.w  d6,d0
        lsl.w   #4,d0
        adda.w  d0,a3
        cmpi.w  #MV_OK,(MV_MAGICO).w
        beq.s   .ja
        lea     (MV_BASE).w,a0
        moveq   #(MV_TAM*2/4)-1,d0
.zera:  clr.l   (a0)+
        dbra    d0,.zera
        clr.w   (MV_NBUF).w
        move.w  #MV_OK,(MV_MAGICO).w
.ja:    cmpi.w  #2,(MJ_QFASE).w         ; fase nova: nada do quadro anterior vale (buffer, recarga, dash)
        bhi.s   .ok
        clr.l   (a3)                    ; os contadores de teste ($C-$F) continuam
        clr.l   (4,a3)
        clr.l   (8,a3)
.ok:    rts

; Endereços do controle do jogador d6: a0 = pressed, a1 = latch, a2 = held; d1 = held, d2 = pressed,
; d3 = released (palavras)
MvPad:
        moveq   #0,d0
        move.b  ($9D,a4),d0
        andi.w  #1,d0
        add.w   d0,d0
        lea     (MJ_PRESSED).w,a0
        suba.w  d0,a0
        lea     (MJ_LATCH).w,a1
        suba.w  d0,a1
        lea     (MJ_RELEASED).w,a2
        suba.w  d0,a2
        move.w  (a2),d3
        lea     (MJ_HELD).w,a2
        suba.w  d0,a2
        move.w  (a2),d1
        move.w  (a0),d2
        rts

; Z = 1 se o estado d4 é livre (o jogador está no comando)
MvLivre:
        movea.l (a4),a0
        cmp.l   ($A6,a0),d4             ; XPlayer_StateControl (da classe)
        beq.s   .sim
        lea     TabLivre(pc),a0
.cada:  tst.l   (a0)
        beq.s   .nao
        cmp.l   (a0)+,d4
        bne.s   .cada
.sim:   cmp.b   d0,d0
        rts
.nao:   moveq   #1,d0                   ; Z = 0
        rts

TabLivre:
        dc.l    ST_WALKINI, ST_WALK, ST_STANDINI, ST_STAND, ST_CROUCHINI, ST_CROUCH, ST_CROUCHLOOK
        dc.l    ST_LOOKUP, ST_DOUBLEJ, 0

; byte (a0) -= d5, sem passar de 0
MvDec:  move.b  (a0),d0
        beq.s   .z
        sub.b   d5,d0
        bcc.s   .p
        moveq   #0,d0
.p:     move.b  d0,(a0)
.z:     rts

dec     macro   off
        lea     (off,a3),a0
        bsr     MvDec
        endm

; ---------------------------------------------------------------------------
MvQuadro:
        moveq   #1,d5                   ; d5 = passo (2 no passo duplo do 2P)
        tst.b   (MJ_PASSO2).w
        beq.s   .p1
        moveq   #2,d5
.p1:    bsr     MvPad
        move.l  ($5C,a4),d4             ; d4 = estado

        ; dash interrompido por fora (troca de X-Men, roteiro, queda da tela): esquece
        lea     EstadoDash(pc),a0
        cmpa.l  d4,a0
        beq.s   .dashok
        clr.b   (MV_DASH,a3)
.dashok:
        ; relógios
        tst.b   (MV_DASH,a3)
        bne.s   .semrec
        dec     MV_REC
.semrec:
        dec     MV_BUF
        move.b  (MV_TOQT,a3),d0
        add.b   d5,d0
        bcc.s   .t1
        moveq   #-1,d0
.t1:    move.b  d0,(MV_TOQT,a3)
        move.b  (MV_ATQT,a3),d0
        add.b   d5,d0
        bcc.s   .t2
        moveq   #-1,d0
.t2:    move.b  d0,(MV_ATQT,a3)

        bsr     MvLivre
        seq     d6                      ; d6.b = $FF se livre (o jogador fica em (9D,a4) daqui em diante)

        ; +6 $2000 = escalando (Wolverine/Nightcrawler: parede, teto, agarrar). Num estado livre ele não vale:
        ; ligado, o jogador afunda no chão e nunca pousa (Wolverine preso na Sibéria, v0.5). Escalada também
        ; não é ataque: não se cancela nem vira dash.
        btst    #5,($6,a4)
        beq.s   .semesc
        clr.b   (MV_ATQ,a3)
        clr.b   (MV_PEND,a3)
        tst.b   d6
        beq.s   .semesc
        bclr    #5,($6,a4)
.semesc:

        ; ---- ataque de B em andamento (para o cancelamento)
        tst.b   (MV_PEND,a3)
        beq.s   .sempend
        clr.b   (MV_PEND,a3)
        tst.b   d6
        bne.s   .sempend
        move.b  #1,(MV_ATQ,a3)
        clr.b   (MV_ATQT,a3)
.sempend:
        tst.b   d6
        beq.s   .naolivre
        clr.b   (MV_ATQ,a3)
        move.w  (a1),d0                 ; B no latch num estado livre: o ataque começa neste quadro
        andi.w  #B_B,d0
        beq.s   .naolivre
        move.b  #1,(MV_PEND,a3)
.naolivre:
        btst    #6,($7,a4)              ; +6 $40: piscando de dor
        bne.s   .semataq
        tst.w   ($68,a4)
        bgt.s   .vivo
.semataq:
        clr.b   (MV_ATQ,a3)
.vivo:  btst    #5,($6,a4)              ; escalando (o B que virou agarrar não é ataque)
        bne.s   .naoatq
        cmpi.b  #ATQ_MAX,(MV_ATQT,a3)
        bls.s   .vivo2
.naoatq:
        clr.b   (MV_ATQ,a3)
.vivo2:
        ; ---- coyote time
        if      MOV_COYOTE
        btst    #4,($4,a4)              ; +4 $1000: no ar
        bne.s   .coyar
        moveq   #0,d0
        tst.b   d6
        beq.s   .coyset
        moveq   #MOV_COYOTE,d0
.coyset:
        move.b  d0,(MV_COY,a3)
        bra.s   .coyfim
.coyar: btst    #3,($93,a4)             ; +$90 bit 8: pulou (ou desceu pelo piso fino)
        bne.s   .coyzero
        tst.b   d6
        beq.s   .coyzero
        cmp.l   #ST_DOUBLEJ,d4
        beq.s   .coyzero
        tst.b   (MV_COY,a3)
        beq.s   .coyfim
        move.w  d2,d0
        andi.w  #B_C,d0
        bne.s   .coypula
        dec     MV_COY
        bra.s   .coyfim
.coypula:
        move.l  a4,-(sp)                ; pulo do chão (vtable +$82: som, gravidade, vy, bit 8)
        movea.l (a4),a0
        movea.l ($82,a0),a0
        jsr     (a0)
        addq.l  #4,sp
        bsr     MvPad
        andi.w  #$FFDF,(a0)             ; o mesmo aperto não vira pulo duplo neste quadro
        andi.w  #$FFDF,(a1)
        andi.w  #$FFDF,d2
        addq.b  #1,(MV_NCOY,a3)
        clr.b   (MV_BUF,a3)
.coyzero:
        clr.b   (MV_COY,a3)
.coyfim:
        endif

        ; ---- buffer de pulo
        if      MOV_BUFFER
        bsr     MvPad                   ; a0/a1 de novo (MvDec e MvLivre usam a0)
        btst    #4,($4,a4)
        beq.s   .bufchao
        move.b  ($93,a4),d0             ; pulo duplo aconteceu desde o aperto: o aperto já foi usado
        andi.b  #4,d0
        cmp.b   (MV_BUFDJ,a3),d0
        beq.s   .bufdj
        clr.b   (MV_BUF,a3)
.bufdj: move.w  d2,d1
        andi.w  #B_C,d1
        bne.s   .bufarma
        tst.b   (MV_BUF,a3)             ; Magneto: o toque perto do chão virou voo por um instante e freou a queda:
        beq.s   .buffim                 ; ao soltar, o buffer recomeça (senão vencia antes do pouso)
        cmpi.l  #CLASSE_MAGNETO,(a4)
        bne.s   .buffim
        move.l  (MAG_HOVER).l,d1
        cmp.l   ($44,a4),d1
        bne.s   .buffim
        btst    #5,d3                   ; C solto agora
        beq.s   .buffim
.bufarma:
        move.b  #MOV_BUFFER,(MV_BUF,a3)
        move.b  d0,(MV_BUFDJ,a3)
        bra.s   .buffim
.bufchao:
        tst.b   (MV_BUF,a3)
        beq.s   .buffim
        btst    #1,($92,a4)             ; +$90 $200: o pouso já foi processado (Land)
        beq.s   .buffim
        tst.b   d6
        bne.s   .bufpula
        cmp.l   #ST_HARDLAND,d4         ; aterrissagem forte (Beast pousa assim de todo pulo cheio):
        beq.s   .bufpula                ; sai dela com o aperto, como o original com qualquer botão
        cmp.l   #ST_HARDLAND_CYC,d4
        beq.s   .bufpula
        cmp.l   #ST_HARDLAND_GAM,d4
        bne.s   .buffim
.bufpula:
        ori.w   #B_C,(a0)               ; C apertado agora (XPlayer_ActionPressed) e no latch (pulo)
        ori.w   #B_C,(a1)
        clr.b   (MV_BUF,a3)
        addq.w  #1,(MV_NBUF).w
.buffim:
        bsr     MvPad                   ; d1 = held de novo
        endif

        ; ---- pulo variável: soltou C subindo
        if      MOV_CORTE
        btst    #4,($4,a4)
        beq.s   .cortefim
        move.w  d3,d0
        andi.w  #B_C,d0
        beq.s   .cortefim
        btst    #3,($93,a4)
        beq.s   .cortefim
        tst.w   ($18,a4)
        bge.s   .cortefim
        tst.b   d6
        bne.s   .cortepode
        tst.b   (MV_ATQ,a3)
        beq.s   .cortefim
.cortepode:
        cmpi.l  #CLASSE_MAGNETO,(a4)    ; Magneto voando para cima: soltar o C não é pulo curto
        bne.s   .corta
        move.l  (MAG_HOVER).l,d0
        cmp.l   ($44,a4),d0
        beq.s   .cortefim
.corta: movea.l ($8C,a4),a0             ; quadros de subida = (vy - vy do pulo) / gravidade (registro)
        move.w  ($18,a4),d0
        sub.w   ($10,a0),d0
        ble.s   .cortaja                ; vy ainda >= o do pulo (pulo duplo mais forte): começo
        tst.w   ($E,a0)
        beq.s   .cortaja
        andi.l  #$FFFF,d0
        divu    ($E,a0),d0
        cmpi.w  #CORTE_JANELA,d0
        bhs.s   .cortefim
.cortaja:
        move.w  ($18,a4),d0
        muls    #PULO_CORTE,d0
        asr.l   #8,d0
        move.w  d0,($18,a4)
.cortefim:
        endif

        ; ---- ataque cancelável
        if      MOV_CANCELA
        tst.b   (MV_ATQ,a3)
        beq.s   .cancfim
        tst.b   d6
        bne.s   .cancfim
        btst    #4,($4,a4)
        bne.s   .cancar
        cmpi.b  #ATQ_PULO_MIN,(MV_ATQT,a3)
        blo.s   .cancfim
        move.w  (a1),d0                 ; C no latch: pula
        andi.w  #B_C,d0
        bne.s   .cancela
        cmpi.b  #ATQ_ANDAR_MIN,(MV_ATQT,a3)
        blo.s   .cancfim
        move.w  d1,d0                   ; direção segura: anda
        andi.w  #B_ESQ|B_DIR,d0
        beq.s   .cancfim
        or.w    d0,(a1)                 ; como o XPlayer_AttackRecover: a direção volta ao latch
        bra.s   .cancela
.cancar:
        cmpi.b  #ATQ_PULO_MIN,(MV_ATQT,a3)
        blo.s   .cancfim
        move.w  d2,d0
        andi.w  #B_C,d0
        beq.s   .cancfim
        move.l  a4,-(sp)                ; no ar só com pulo duplo disponível (vtable +$92)
        movea.l (a4),a0
        movea.l ($92,a0),a0
        jsr     (a0)
        addq.l  #4,sp
        tst.b   d0
        sne     d4
        bsr     MvPad
        tst.b   d4
        beq.s   .cancfim
.cancela:
        movea.l (a4),a0
        move.l  ($A6,a0),d4
        move.l  d4,($5C,a4)
        clr.w   ($6C,a4)
        andi.l  #$FFDFFFFF,($90,a4)      ; ataque agachado
        clr.b   (MV_ATQ,a3)
        addq.b  #1,(MV_CANC,a3)
        st      d6                      ; agora está livre
.cancfim:
        endif

        ; ---- dash: toque duplo (3 botões) ou Y (6 botões)
        if      MOV_DASH
        moveq   #0,d0
        move.b  ($9D,a4),d0
        andi.w  #1,d0
        add.w   d0,d0
        lea     (MJ_RAW).w,a2
        move.w  (a2,d0.w),d0
        moveq   #0,d4                   ; d4.b = direção pedida (4/8), $FF = virado para onde olha
        btst    #15,d0
        bne.s   .dsfim                  ; sem controle
        btst    #14,d0
        beq.s   .toque                  ; 3 botões
        move.w  d2,d0
        andi.w  #B_Y,d0
        beq.s   .seistoque
        if      DASH_Y_TRAS
        moveq   #-2,d4                  ; $FE: esquiva para trás
        bra.s   .tqfim
        endif
        move.w  d1,d4
        andi.w  #B_ESQ|B_DIR,d4
        bne.s   .tqfim
        st      d4
        bra.s   .tqfim
.seistoque:
        if      DASH_TOQUE_6B = 0
        bra.s   .tqfim
        endif
.toque: move.w  d2,d0                   ; toque (aperto) numa direção
        andi.w  #B_ESQ|B_DIR,d0
        beq.s   .tqfim
        cmpi.w  #B_ESQ|B_DIR,d0
        beq.s   .tqfim
        cmp.b   (MV_TOQD,a3),d0
        bne.s   .tqnovo
        cmpi.b  #TOQUE_JANELA,(MV_TOQT,a3)
        bhi.s   .tqnovo
        move.b  d0,d4
        clr.b   (MV_TOQD,a3)
        bra.s   .tqfim
.tqnovo:
        move.b  d0,(MV_TOQD,a3)
        clr.b   (MV_TOQT,a3)
.tqfim:
        tst.b   d4
        beq.s   .dsfim
        tst.b   (MV_DASH,a3)
        bne.s   .dsfim
        tst.b   (MV_REC,a3)
        bne.s   .dsfim
        tst.b   d6
        bne.s   .dspode
        tst.b   (MV_ATQ,a3)             ; o dash também cancela ataque
        beq.s   .dsfim
.dspode:
        bsr     ComecaDash
.dsfim:
        endif

        ; ---- virada na hora no chão (sem a inércia original)
        if      MOV_ACEL
        btst    #4,($4,a4)
        bne.s   .virafim
        cmpi.l  #ST_WALK,($5C,a4)
        bne.s   .virafim
        move.w  ($16,a4),d0
        beq.s   .virafim
        bmi.s   .indoesq
        btst    #2,d1                   ; indo à direita com esquerda segura
        beq.s   .virafim
        btst    #3,d1
        bne.s   .virafim
        clr.w   ($16,a4)
        bra.s   .virafim
.indoesq:
        btst    #3,d1
        beq.s   .virafim
        btst    #2,d1
        bne.s   .virafim
        clr.w   ($16,a4)
.virafim:
        endif
        rts

        if      MOV_DASH
; d4.b: 4 esquerda, 8 direita, $FF para onde olha. Liga o estado do dash, que roda neste mesmo quadro.
ComecaDash:
        moveq   #0,d0
        cmpi.b  #-2,d4
        bne.s   .frente
        moveq   #3,d0                   ; para trás: à esquerda se olha para a direita
        btst    #4,($2E,a4)
        beq.s   .dir
        moveq   #2,d0
        bra.s   .dir
.frente:
        cmpi.b  #B_ESQ,d4
        beq.s   .esq
        cmpi.b  #B_DIR,d4
        beq.s   .dir
        btst    #4,($2E,a4)             ; +$2E bit 4: virado à esquerda
        beq.s   .dir
.esq:   moveq   #1,d0
.dir:   move.b  d0,(MV_DDIR,a3)
        move.b  #DASH_QUADROS,(MV_DASH,a3)
        clr.b   (MV_DAR,a3)
        btst    #4,($4,a4)
        beq.s   .chao
        move.b  #1,(MV_DAR,a3)
.chao:  clr.b   (MV_ATQ,a3)
        clr.b   (MV_COY,a3)
        clr.b   (MV_BUF,a3)
        addq.w  #1,(MV_NDASH,a3)
        cmpi.w  #DASH_INVUL,($6A,a4)
        bge.s   .invok
        move.w  #DASH_INVUL,($6A,a4)
.invok: andi.l  #$FFDFFFFF,($90,a4)
        clr.l   ($44,a4)                ; animação nova (a do andar/correr, no estado)
        clr.w   ($6C,a4)
        lea     EstadoDash(pc),a0
        move.l  a0,($5C,a4)
        rts

; ---------------------------------------------------------------------------
; Estado do dash (+$5C): 8(sp) = jogador, como os estados do jogo
; ---------------------------------------------------------------------------
EstadoDash:
        movem.l d1-d6/a0-a4,-(sp)
        movea.l (4+44,sp),a4
        moveq   #0,d6
        move.b  ($9D,a4),d6
        andi.w  #1,d6
        lea     (MV_BASE).w,a3
        move.w  d6,d0
        lsl.w   #4,d0
        adda.w  d0,a3
        moveq   #1,d5
        tst.b   (MJ_PASSO2).w
        beq.s   .p1
        moveq   #2,d5
.p1:    move.w  #DASH_VEL,d0
        move.b  (MV_DDIR,a3),d1
        btst    #0,d1
        beq.s   .vxd
        neg.w   d0
.vxd:   btst    #1,d1
        bne.s   .vx                     ; esquiva: não vira
        bclr    #4,($2E,a4)
        btst    #0,d1
        beq.s   .vx
        bset    #4,($2E,a4)
.vx:    move.w  d0,($16,a4)
        clr.w   ($1E,a4)
        move.w  #DASH_VEL,($22,a4)
        tst.b   (MV_DAR,a3)
        beq.s   .anim
        clr.w   ($18,a4)                ; no ar: reto, sem gravidade
        clr.w   ($20,a4)
.anim:  btst    #1,(MV_DDIR,a3)
        beq.s   .corre
        bsr     QuadroEsquiva
        bra.s   .conta
.corre: movea.l ($8C,a4),a0             ; animação de correr (como o XPlayer_StateWalk)
        movea.l a0,a1
        adda.w  ($3E,a1),a0
        move.l  a0,-(sp)
        movea.l ($8C,a4),a0
        movea.l a0,a1
        adda.w  ($42,a1),a0
        move.l  a0,-(sp)
        move.l  a4,-(sp)
        jsr     (F_SETWALKANIM).l
        lea     ($C,sp),sp
.conta: move.b  (MV_DASH,a3),d0
        sub.b   d5,d0
        bhi.w   .segue
        ; fim: velocidade de andar na mesma direção, recarga, controle
        clr.b   (MV_DASH,a3)
        move.b  #DASH_RECARGA,(MV_REC,a3)
        movea.l ($8C,a4),a0
        btst    #1,(MV_DDIR,a3)
        beq.s   .fimcorre
        moveq   #0,d0                   ; esquiva: para (no ar, cai reto com a gravidade normal)
        btst    #4,($4,a4)
        beq.s   .fimvx
        move.w  ($E,a0),($20,a4)
        bra.s   .fimvx
.fimcorre:
        btst    #4,($4,a4)
        bne.s   .fimar
        move.w  ($1C,a0),d0             ; andar máx.
        move.w  d0,($22,a4)
        btst    #0,(MV_DDIR,a3)
        beq.s   .fimvx
        neg.w   d0
        bra.s   .fimvx
.fimar: move.w  ($12,a0),d0             ; no ar: máx. do ar e gravidade normal
        move.w  d0,($22,a4)
        move.w  ($E,a0),($20,a4)
        btst    #0,(MV_DDIR,a3)
        beq.s   .fimvx
        neg.w   d0
.fimvx: move.w  d0,($16,a4)
        move.w  d6,d0                   ; direção segura volta ao latch (o andar continua)
        add.w   d0,d0
        lea     (MJ_HELD).w,a0
        suba.w  d0,a0
        move.w  (a0),d1
        andi.w  #B_ESQ|B_DIR,d1
        lea     (MJ_LATCH).w,a0
        suba.w  d0,a0
        or.w    d1,(a0)
        movea.l (a4),a0
        move.l  ($A6,a0),($5C,a4)
        bra.s   .sai
.segue: move.b  d0,(MV_DASH,a3)
.sai:   clr.w   ($6C,a4)
        moveq   #8,d0
        and.w   ($4,a4),d0
        movem.l (sp)+,d1-d6/a0-a4
        rts

; Quadro fixo da esquiva: o último do pulo (descendo) de cada personagem, achado pelo registro +$8C.
; Faz o que o Actor_SetFrame ($15E410) faz: +$2F = quadro; se mudou, limpa +$2E bit 5 e liga +4 bit 3.
QuadroEsquiva:
        clr.l   ($44,a4)                ; sem script de animação
        move.l  ($8C,a4),d0
        lea     TabEsquiva(pc),a0
.busca: move.l  (a0)+,d1
        beq.s   .nada
        cmp.l   d0,d1
        beq.s   .achou
        addq.l  #2,a0
        bra.s   .busca
.achou: move.w  (a0),d0
        move.b  d0,($2F,a4)
        cmp.b   ($38,a4),d0
        beq.s   .igual
        bclr    #5,($2E,a4)
        bset    #3,($5,a4)
.nada:  rts
.igual: bset    #5,($2E,a4)
        rts

TabEsquiva:                             ; registro, quadro (medidos no pulo em 14/12/2026)
        dc.l    $182A16
        dc.w    $0E                     ; Beast
        dc.l    $1E2A52
        dc.w    $13                     ; Cyclops
        dc.l    $1CEE64
        dc.w    $1E                     ; Gambit
        dc.l    $1A6180
        dc.w    $22                     ; Nightcrawler
        dc.l    $1B9002
        dc.w    $14                     ; Psylocke
        dc.l    $1964F4
        dc.w    $34                     ; Wolverine
        dc.l    $1CD99C
        dc.w    $2B                     ; Magneto
        dc.l    0
        endif

        fimnovo

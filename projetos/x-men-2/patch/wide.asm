; ---------------------------------------------------------------------------
; Passo 4: vista larga (Genesis Plus GX Wide, 400 px) e câmera moderna
; ---------------------------------------------------------------------------
; Incluído pelo main.asm. Mapa: o port do crabsmack (xmen2-pc, MIT), que listou cada ponto da
; largura (docs/NOTES.md "E5: 16:9"). Cortes simples gerados por gerar_wide.py (wide_cortes.inc).
;
; O núcleo Wide mostra 40 px a mais de cada lado da vista de 320 (tela x = mundo x - câmera + 40;
; sprite: x na tela = X - 88). O jogo não sabe disso: o mod DETECTA o núcleo no boot (dois sprites
; sobrepostos em X = 460 só são desenhados no Wide, e só então a VDP liga a flag de colisão) e
; preenche a margem M: 40 no Wide, 0 no normal. Com M = 0 toda constante volta ao valor original:
; no núcleo normal o jogo é o de antes (menos a câmera nova, que vale nos dois).

; RAM do mod: $FFFF00-$FFFF7F (depois da fila de DMA; ver NOTAS "RAM do mod")
WS_M            equ     $FFFF00         ; word: margem (0 ou WS_MARGEM)
WS_NEGM         equ     $FFFF02         ; word: -margem
WS_WIDE         equ     $FFFF04         ; byte: 1 = núcleo Wide detectado
WS_ST           equ     $FFFF06         ; 2 bytes: status da VDP nas sondas em X = 40 e X = 460 (bit 5 = colisão)
CAM_OX          equ     $FFFF08         ; long: câmera suavizada x (24.8)
CAM_OY          equ     $FFFF0C         ; long: y
CAM_LX          equ     $FFFF10         ; word: look-ahead x atual (8.8)
CAM_LY          equ     $FFFF12         ; word: look-ahead y atual (8.8)
CAM_OK          equ     $FFFF14         ; byte: CAM_OX/OY valem (0 = pular para o alvo)
CAM_SAIDA_X     equ     $FFFF16         ; word: última saída (teste)
CAM_SAIDA_Y     equ     $FFFF18         ; word
WS_MAGICO       equ     $FFFF1A         ; word: $5741 depois da detecção (teste)
WS_CARTA        equ     $FFFF1C         ; long: 50 + M (cartas do Gambit: some além disto à esquerda)
CAM_REAL_X      equ     $FFFF20         ; word: g_CameraX depois do último Cam_SetPos da câmera nova
CAM_REAL_Y      equ     $FFFF22         ; word: g_CameraY idem (diferente na entrada = alguém mexeu: ressincroniza)
FX_VEZ          equ     $FFFF24         ; byte: plano que o espelho das faixas refaz agora (bit 0: 0 = A, 1 = B)
CAM_LADO        equ     $FFFF26         ; 2 bytes (P1, P2): lado em que olha, 0 = direita, $FF = esquerda
CAM_MIRA        equ     $FFFF28         ; 2 bytes: mira -1 cima, 1 baixo, 2 = viagem do teleporte, 0 nada
CAM_PARADO      equ     $FFFF2A         ; 2 bytes: 1 = parado no chão e no comando
CAM_SEG         equ     $FFFF2C         ; 2 bytes: quadros segurando cima ou baixo parado (até LOOK_ESPERA)
CAM_SEGD        equ     $FFFF2E         ; 2 bytes: para onde segura (-1, 1)
CAM_PASSO       equ     $FFFF30         ; byte: passo do quadro (2 no passo duplo do 2P)
CAM_PROP        equ     $FFFF31         ; byte: 0 = a câmera começa agora; 1 = x do jogo; 2 = x próprio
CAM_BASEX       equ     $FFFF32         ; word: x do jogador (2P: o meio) no último quadro de x próprio
CAM_VOLTA       equ     $FFFF34         ; word: velocidade com que o look-ahead y volta
CAM_FICA        equ     $FFFF36         ; 2 bytes: mira guardada depois do disparo (-1 cima, 1 baixo, 0 nada)
CAM_FICAR       equ     $FFFF38         ; 2 bytes: 1 = ela foi feita no ar (pular do chão a desfaz)
CAM_CAI         equ     $FFFF3A         ; 2 bytes: quadros seguidos caindo mais rápido que QUEDA_VY
CAM_AVANCA      equ     $FFFF3C         ; word: px que a câmera vai à frente na queda longa (0 = não é queda longa)
CAM_MAG         equ     $FFFF3E         ; 2 bytes (v0.18): bits 0-3 quadros com A ou B do Magneto, 4 queda com baixo agora,
                                        ; 5 no quadro anterior, 6 voo guardado para baixo, 7 para cima
WS_FIMRAM       equ     $FFFF80         ; wide_cortes.inc usa $FFFF40-$FFFF7F

WS_MARGEM       equ     40              ; px de cada lado no Wide (10 colunas extras = 400 px)

; Câmera (valores de sensação)
        ifndef CAM_MODERNA
CAM_MODERNA     equ     1               ; 0 = câmera original (-D CAM_MODERNA=0)
        endif
CAM_SUAVE       equ     6               ; fração por quadro que a câmera anda até o alvo, em 16 avos
CAM_VMAX        equ     16              ; px por quadro no máximo (fora isto, o salto é instantâneo)
CAM_PULO        equ     96              ; y: alvo mais longe que isto vai direto (troca de sala, volta)
CAM_PULO_X      equ     200             ; x: idem (virar de um lado para o outro no Wide são 160 px)
; look-ahead x
LOOK_X          equ     64              ; px à frente do lado em que o herói olha, em 4:3
LOOK_X_W        equ     80              ; idem no Wide
LOOK_X_QUADROS  equ     30              ; quadros para virar de um lado para o outro (0,5 s)
; look-ahead y: olhar parado e mirar andam a mesma distância
LOOK_Y          equ     80              ; px para cima ou para baixo
LOOK_ESPERA     equ     30              ; quadros parado segurando cima até a vista andar (0,5 s)
LOOK_ESPERA_B   equ     60              ; o mesmo para baixo (1 s): agachar é para desviar; golpe e poder zeram (v0.18)
LOOK_SEGURA_VEL equ     $400            ; velocidade do olhar parado, ida e volta (8.8: 4 px por quadro)
LOOK_MIRA_VEL   equ     $800            ; velocidade da mira, ida e volta (80 px em 10 quadros, ~0,2 s)
MAG_ESPERA      equ     6               ; quadros com A ou B seguro até o Magneto mirar (~0,1 s, v0.18)
MIRA_CARGA      equ     12              ; carga do poder (+$9E, 0-$20) a partir da qual é mira e não toque (~0,1 s)
VISTA_PE_MAX    equ     224             ; olhando para cima: o pé do herói vai no máximo até esta linha da tela
VISTA_PE_MIN    equ     64              ; olhando para baixo: no mínimo até esta (a cabeça ainda aparece)
VISTA_LADO      equ     20              ; 2P: px entre cada jogador e a borda da vista
; antecipação de queda e subida (1P)
LOOK_QUEDA      equ     48              ; px a mais para baixo caindo rápido
LOOK_SUBIDA     equ     24              ; px a mais para cima subindo rápido
LOOK_VY         equ     $280            ; vy (1/256 px) a partir da qual conta subida/queda
; queda longa (1P e, com os dois caindo, 2P): a vista desce até o herói ficar perto do topo da tela
QUEDA_VY        equ     $300            ; vy a partir da qual a queda conta (o voo do Magneto desce a $280)
QUEDA_CURTA     equ     28              ; quadros caindo que ainda são pulo comum (~200 px de queda)
QUEDA_PE        equ     96              ; linha da tela em que o pé fica (o mais alto, do pé ao cabelo, tem ~88 px)
QUEDA_VEL       equ     $300            ; velocidade com que a vista vai (8.8: 3 px por quadro)
QUEDA_ENTRA     equ     32              ; quadros para a câmera deixar de ficar para trás do herói
QUEDA_VMAX      equ     24              ; px por quadro no máximo (o herói cai a até 16)
QUEDA_VOLTA     equ     45              ; quadros da volta ao neutro depois do pouso
LOOK_Y_VEL      equ     $180            ; px 8.8 por quadro indo; volta à metade

        include "wide_cortes.inc"

; ---------------------------------------------------------------------------
; Detecção do núcleo, no boot (Game_Main $54A2: jsr Sys_InitHardware / jsr Spr_InitLinks)
        hook    $0054A2, DetectaWide, 8
        novo
DetectaWide:
        move.w  sr,-(sp)
        move.w  #$2700,sr
        movem.l d0-d2/a0-a2,-(sp)
        SondaWide WS_WIDE, WS_ST        ; ferramentas/asm/nucleo.inc
        bsr.w   WsPreenche
        movem.l (sp)+,d0-d2/a0-a2
        move.w  (sp)+,sr
        jsr     ($4192,a5)              ; refaz: Sys_InitHardware
        jmp     ($5042,a5)              ; Spr_InitLinks (volta direto para Game_Main)
        SondaWideDados

; Preenche as variáveis de largura (WsTabela: base + mult * M)
WsPreenche:
        MargemWide WS_WIDE, WS_MARGEM, WS_M, WS_NEGM, WsTabela
        tst.b   (WS_WIDE).w
        beq.s   .ok
        move.l  #-$8000,(WSV_SPRDRAW).w ; Spr_Draw: sempre o caminho com corte por peça
        clr.w   (WSV_ESTREITO).w        ; streamer: o plano inteiro (64 colunas)
.ok:    moveq   #50,d0
        add.w   d1,d0
        move.l  d0,(WS_CARTA).w
        move.w  #$5741,(WS_MAGICO).w
        clr.b   (CAM_OK).w
        rts

        include "wide_tabela.inc"
        fimnovo

; ---------------------------------------------------------------------------
; Limites da câmera: [mín + M, máx - M]; faixa menor que 2M (sala de 320, arena) = o meio.
; Os 7 lugares que prendem g_CameraX iguais (32 bytes: move/cmp/ble/move/move/cmp/bge/move).
CAMX            equ     -$348E          ; g_CameraX
CAMMINX         equ     -$3A90
CAMMAXX         equ     -$3A8E
CAMY            equ     -$3490
CAMMINY         equ     -$3A94
CAMMAXY         equ     -$3A92

WsPrende macro  ende
        hook    ende, PrendeCamX, 32
        endm
        WsPrende $00FC22                ; AvalonB1_ScrollCameraTo
        WsPrende $0AD6B8                ; SavageA2_CamApply
        WsPrende $0FC7C2                ; SiberiaB1_CamApply
        WsPrende $10B7C4                ; SpaceA1_CamApply
        WsPrende $1F5854                ; Level_LoadMaps
        WsPrende $1F5F94                ; Cam_SetPos
        WsPrende $1F6100                ; Cam_SetPosScaled

        novo
; d0 = limite baixo, d1 = limite alto, com a margem (usa só d0/d1)
LimitesX:
        move.w  (CAMMINX,a5),d0
        move.w  (CAMMAXX,a5),d1
        tst.w   (WS_M).w
        beq.s   .fim
        add.w   (WS_M).w,d0
        sub.w   (WS_M).w,d1
        cmp.w   d0,d1
        bge.s   .fim
        move.w  (CAMMINX,a5),d0         ; faixa estreita: o meio
        add.w   (CAMMAXX,a5),d0
        asr.w   #1,d0
        move.w  d0,d1
.fim:   rts

PrendeCamX:
        move.l  d1,-(sp)
        bsr.s   LimitesX
        cmp.w   (CAMX,a5),d1            ; como o original: primeiro o máximo, depois o mínimo
        bge.s   .min
        move.w  d1,(CAMX,a5)
.min:   cmp.w   (CAMX,a5),d0
        ble.s   .ok
        move.w  d0,(CAMX,a5)
.ok:    move.l  (sp)+,d1
        move.w  (CAMX,a5),d0            ; o original deixa d0 = g_CameraX
        rts

; Cam_TrackPlayer $1616E6: d6 = x calculado, grava em $30(a4) se passar (24 bytes)
PrendeTrack:
        movem.l d0-d1,-(sp)
        bsr.s   LimitesX
        cmp.w   d1,d6
        ble.s   .min
        move.w  d1,($30,a4)
.min:   cmp.w   d0,d6
        bge.s   .ok
        move.w  d0,($30,a4)
.ok:    movem.l (sp)+,d0-d1
        rts
        fimnovo
        hook    $1616E6, PrendeTrack, 24

; MagnetoBoss_StateWaitCamera $0377E0: espera g_CameraX >= $750 (16 px antes do limite $760). Com a
; margem a câmera para em $738 e o chefe ficava parado para sempre (bug achado pelo port). O ponto
; vira min($750, limite alto com margem), na espera e na zona de câmera.
        hookjmp $0377E0, MagnetoEspera, 8      ; cmpi.w #$750,g_CameraX / blt.s $37814
        remendo $0377F2, 4                      ; pea ($750).w -> o ponto calculado
        move.l  d2,-(sp)
        nop
        fimremendo
        novo
MagnetoEspera:
        movem.l d0-d1,-(sp)
        bsr.w   LimitesX
        move.w  #$750,d2
        cmp.w   d1,d2
        ble.s   .p
        move.w  d1,d2
.p:     ext.l   d2
        movem.l (sp)+,d0-d1
        cmp.w   (CAMX,a5),d2
        bgt.s   .espera
        jmp     ($0377E8).l
.espera:
        jmp     ($037814).l
        fimnovo

; ---------------------------------------------------------------------------
; Streamer do mapa (Map_StreamColumns $15F1F8): a distância "desenhado - câmera" ganha +M, e a
; margem do lado direito (remendo no wide_cortes.inc) vira $B8 - 2M: o plano fica desenhado de
; câmera - 144 a câmera + 368, cobrindo os 400 px. Plano A ($15F230) e B ($15F2FE).
        hook    $15F230, StreamA, 6     ; move.w d0,d1 / sub.w g_FgScrollX(a5),d0 (+ bmi)
        hook    $15F2FE, StreamB, 6     ; move.w d0,d1 / sub.w g_BgScrollX(a5),d0
        novo
StreamA:
        move.w  d0,d1
        sub.w   (-$3AC2,a5),d0
        add.w   (WS_M).w,d0             ; flags de d0 para o bmi
        rts
StreamB:
        move.w  d0,d1
        sub.w   (-$3AC6,a5),d0
        add.w   (WS_M).w,d0
        rts
        fimnovo

; ---------------------------------------------------------------------------
; Cortes com a borda esquerda calculada (o gerador só pega constantes)
; $04E3F6/$04E644: x > -(dx << 1): lsl.l #1,d0 / neg.l d0 / cmp.l Dx,d0 / bge.w (10 bytes)
WsEsqDx macro   ende, reg, fora, segue, nome
        hookjmp ende, nome, 10
        novo
nome:   add.l   d0,d0
        neg.l   d0
        add.w   (WS_NEGM).w,d0          ; d0 é pequeno: palavra basta, mas compara long
        ext.l   d0
        cmp.l   reg,d0
        blt.s   *+8                     ; passa por cima do jmp (6 bytes)
        jmp     (fora).l
        jmp     (segue).l
        fimnovo
        endm
        WsEsqDx $04E468, d4, $04E63A, $04E472, EsqDx1
        WsEsqDx $04E584, d7, $04E63A, $04E58E, EsqDx2
        WsEsqDx $04E6E2, d6, $04E810, $04E6EC, EsqDx3

; $111BAA: x numa variável da pilha (-$12(a6)): moveq/cmp.w/bge.s/cmpi.w #$140/bge.s (16 bytes)
        hookjmp $111CD6, Corte111, 16
        novo
Corte111:
        move.w  (-$12,a6),d0
        cmp.w   (WSV_ESQ20).w,d0
        ble.s   .fora
        cmp.w   (WSV_DIR).w,d0
        bge.s   .fora
        jmp     ($111CE6).l
.fora:  jmp     ($111D48).l
        fimnovo

; FarAcolyte_StateWaitOnScreen ($017AF4): ao aparecer, a casa x = borda esquerda da câmera (ele entra
; deslizando de lá). No Wide a borda visível fica M px antes: casa = câmera - M.
        hook    $017B88, AcolitoCasa, 6
        novo
AcolitoCasa:
        move.w  (CAMX,a5),d0
        add.w   (WS_NEGM).w,d0
        ext.l   d0
        rts
        fimnovo

; ---------------------------------------------------------------------------
; Sprites que dão a volta: o X do sprite tem 9 bits. Um objeto que o jogo pôs fora de 0..511 (x de
; hardware) aparece 512 px adiante, e a vista larga mostra 88..487. Antes de mandar a tabela
; (Level_FrameLoop $1FA67C: move.b #1,g_DmaFlushReq), esconde (y = 0) quem está fora.
        hook    $1FA67C, LimpaSprites, 6
        novo
LimpaSprites:
        tst.b   (WS_WIDE).w
        beq.s   .fim
        movem.l d0-d1/a0-a1,-(sp)
        lea     ($FFE226).l,a0          ; g_SpriteTable
        movea.l a0,a1
        moveq   #79,d1
.lp:    move.w  (6,a1),d0
        cmpi.w  #511,d0
        bls.s   .ok                     ; 0..511 sem sinal
        clr.w   (a1)
.ok:    moveq   #0,d0
        move.b  (3,a1),d0               ; link
        beq.s   .sai
        lsl.w   #3,d0
        lea     (a0,d0.w),a1
        dbra    d1,.lp
.sai:   movem.l (sp)+,d0-d1/a0-a1
.fim:   move.b  #1,(-$1D4A,a5)          ; refaz: g_DmaFlushReq = 1
        rts
        fimnovo

; ---------------------------------------------------------------------------
; Câmera nova 2 (v0.12; decisões de design). No lugar do Cam_ApplyPos ($160FFE, o "apply"
; padrão) e em volta dos apply próprios da SiberiaB1, da SavageA2/A3 e do fim da CloneA5 (`CamEnvolve`).
; O jogo continua calculando a câmera dele (+$30/+$32: zona morta, mola, bordas, travas); por cima disso:
;  - x: com um jogador vivo seguido (ou os dois em 2P) e o eixo solto, a vista fica centrada nele, adiantada
;    LOOK_X (4:3) ou LOOK_X_W (Wide) px para onde ele olha, parado ou correndo. O lado só muda num estado em
;    que o jogador comanda: no meio de um golpe, de um tiro ou da dor fica o de antes. Em 2P: os dois para o
;    mesmo lado adianta, senão centro dos dois; nunca além do que deixa os dois na vista. Agarrado numa
;    parede (a câmera do jogo mostra o lado aberto) ou com o eixo travado (+$4A bit 0): x do jogo;
;  - y: em cima do y do jogo, por ordem: mira (Cyclops, Gambit e Nightcrawler carregando com cima ou baixo)
;    LOOK_Y; antecipação de queda e subida (1P); parado segurando cima por LOOK_ESPERA (baixo: LOOK_ESPERA_B) quadros,
;    LOOK_Y. Só até onde todos os jogadores aparecem (VISTA_PE_MIN..VISTA_PE_MAX). O olhar do jogo (+$5C)
;    fica desligado. Eixo travado (+$4A bit 1): nada;
;  - suavização: CAM_SUAVE/16 da distância por quadro, no máximo CAM_VMAX px; no x, por cima do que o
;    jogador andou (a vista não fica para trás correndo). Longe demais (troca de sala, volta): vai direto.
; A saída fica nos limites (com a margem do Wide) e vai para Cam_SetPos como no original.
        if      CAM_MODERNA
F_TRACK1        equ     $16136E         ; Cam_TrackPlayer
F_TRACK2        equ     $16103C         ; Cam_TrackBoth
CP1             equ     $FFEAA8         ; g_Player1 (P2 = $FFE9B8)
CP2             equ     $FFE9B8

        hookjmp $160FFE, CameraMod, 6
        hookjmp $0FC78A, CamSiberia, 8
        hookjmp $0AD674, CamSavage, 8
        hookjmp $09B8A0, CamClone, 8
        novo
CameraMod:
        link    a6,#0
        movem.l d2-d7/a2-a4,-(sp)
        movea.l (8,a6),a4               ; câmera
        bsr.w   CamCalcula
        move.w  d7,d0
        ext.l   d0
        move.l  d0,-(sp)
        move.w  d6,d0
        ext.l   d0
        move.l  d0,-(sp)
        jsr     ($4E32,a5)              ; Cam_SetPos
        addq.l  #8,sp
CamSai: move.w  (CAMX,a5),(CAM_REAL_X).w
        move.w  (CAMY,a5),(CAM_REAL_Y).w
        movem.l (sp)+,d2-d7/a2-a4
        unlk    a6
        rts

; Cenas com apply próprio (vento, enchente, tremor): recebem a posição pronta em +$30/+$32 e devolvem os
; campos do jogo depois.
CamSiberia:
        pea     ($0FC792).l
        bra.s   CamEnvolve
CamSavage:
        pea     ($0AD67C).l
        bra.s   CamEnvolve
CamClone:
        pea     ($09B8A8).l
CamEnvolve:                             ; (sp) = corpo do original, 4(sp) = volta, 8(sp) = câmera
        link    a6,#0                   ; 4(a6) = corpo, 8(a6) = volta, $C(a6) = câmera
        movem.l d2-d7/a2-a4,-(sp)
        movea.l ($C,a6),a4
        bsr.w   CamCalcula
        move.l  ($30,a4),-(sp)
        move.l  ($2C,a4),-(sp)
        move.w  ($5C,a4),-(sp)
        move.w  d6,($30,a4)
        move.w  d7,($32,a4)
        clr.l   ($2C,a4)
        clr.w   ($5C,a4)
        move.l  a4,-(sp)
        bsr.s   .corpo
        addq.l  #4,sp
        move.w  (sp)+,($5C,a4)
        move.l  (sp)+,($2C,a4)
        move.l  (sp)+,($30,a4)
        move.w  (CAMX,a5),(CAM_REAL_X).w
        move.w  (CAMY,a5),(CAM_REAL_Y).w
        movem.l (sp)+,d2-d7/a2-a4
        unlk    a6
        addq.l  #4,sp
        rts
.corpo: movea.l (4,a6),a0
        link    a6,#0                   ; refaz a entrada do original (link + movem d5-d7/a4 ou d4-d7/a4)
        cmpa.l  #$0FC792,a0
        beq.s   .d4
        cmpa.l  #$09B8A8,a0
        beq.s   .d6
        movem.l d5-d7/a4,-(sp)
        jmp     (a0)
.d4:    movem.l d4-d7/a4,-(sp)
        jmp     (a0)
.d6:    movem.l d6-d7/a4,-(sp)
        jmp     (a0)

; ---------------------------------------------------------------------------
; a4 = câmera. Sai d6/d7 = x/y (px) da vista deste quadro, já suavizados. Usa d0-d7/a0-a3.
CamCalcula:
        move.w  ($30,a4),d6             ; alvo do jogo: x + offsetX
        add.w   ($2C,a4),d6
        move.w  ($32,a4),d7             ; y + offsetY
        add.w   ($2E,a4),d7
        moveq   #1,d0                   ; passo do quadro (2 no passo duplo do 2P)
        add.b   (-$38DE,a5),d0
        move.b  d0,(CAM_PASSO).w
        tst.b   (CAM_OK).w
        beq.s   .zera
        cmpi.w  #3,(-$3A24,a5)          ; g_LevelFrame (FFC7DC): começo de fase
        bhs.s   .semzera
.zera:  clr.b   (CAM_PROP).w
        clr.w   (CAM_LY).w
        clr.w   (CAM_SEG).w
        clr.w   (CAM_FICA).w
        clr.w   (CAM_CAI).w
        clr.w   (CAM_MAG).w
        clr.w   (CAM_LX).w
.semzera:
; --- quem a câmera segue: d5 = 0 ninguém, 1 um jogador (a2), 2 os dois
        moveq   #0,d5
        move.l  (8,a4),d0
        andi.l  #$FFFFFF,d0
        cmpi.l  #F_TRACK2,d0
        bne.s   .um
        cmpi.b  #2,(-$38E0,a5)          ; g_PlayersAlive
        bne.w   .ninguem
        lea     (CP2).w,a2
        bsr.w   CamVivo
        bne.w   .ninguem
        bsr.w   CamJogador
        lea     (CP1).w,a2
        bsr.w   CamVivo
        bne.w   .ninguem
        bsr.w   CamJogador
        moveq   #2,d5
        bra.s   .meta
.um:    cmpi.l  #F_TRACK1,d0
        bne.w   .ninguem
        movea.l ($24,a4),a2
        cmpa.w  #CP1&$FFFF,a2
        beq.s   .jog
        cmpa.w  #CP2&$FFFF,a2
        bne.w   .ninguem
.jog:   bsr.w   CamVivo
        bne.w   .morto
        bsr.w   CamJogador
        moveq   #1,d5
; --- look-ahead x: d4 = meta (8.8)
.meta:  clr.w   ($5C,a4)                ; olhar do jogo: quem olha é o look-ahead y daqui
        moveq   #0,d0
        move.b  ($9D,a2),d0             ; 2P: a2 = P1
        andi.w  #1,d0
        lea     (CAM_LADO).w,a0
        move.b  (a0,d0.w),d1
        cmpi.b  #2,d5
        bne.s   .lado
        cmp.b   (1,a0),d1
        bne.s   .centro
.lado:  move.w  #LOOK_X<<8,d4
        move.w  #(LOOK_X*2*256)/LOOK_X_QUADROS,d2
        tst.b   (WS_WIDE).w
        beq.s   .norm
        move.w  #LOOK_X_W<<8,d4
        move.w  #(LOOK_X_W*2*256)/LOOK_X_QUADROS,d2
.norm:  tst.b   d1
        beq.s   .anda
        neg.w   d4
        bra.s   .anda
.centro:
        moveq   #0,d4
        move.w  #(LOOK_X*2*256)/LOOK_X_QUADROS,d2
.anda:  tst.b   (CAM_PROP).w            ; começo de fase (ou câmera que volta): já no lugar
        bne.s   .desliza
        move.w  d4,(CAM_LX).w
.desliza:
        move.w  (CAM_LX).w,d0
        bsr.w   CamPasso
        move.w  d0,(CAM_LX).w
        bsr.w   CamOlharY               ; look-ahead y (CAM_LY), pelo d7 do jogo
        move.w  (CAM_LY).w,d0
        asr.w   #8,d0
        add.w   d0,d7
        add.w   (CAM_AVANCA).w,d7
; --- x próprio
        btst    #0,($4B,a4)             ; eixo travado (arena de chefe)
        bne.w   .xjogo
        cmpi.b  #2,d5
        beq.s   .dois
        move.l  a2,-(sp)
        jsr     ($4D72,a5)              ; Player_ClimbState: 2/3 = agarrado numa parede
        addq.l  #4,sp
        cmpi.b  #2,d0
        bhs.w   .xjogo
        move.l  (8,a2),d3
        asr.l   #8,d3
        bra.s   .base
.dois:  move.l  (CP1+8).w,d3
        add.l   (CP2+8).w,d3
        asr.l   #8,d3
        asr.l   #1,d3
.base:  moveq   #0,d2                   ; d2 = quanto a base andou desde o último quadro
        cmpi.b  #2,(CAM_PROP).w
        bne.s   .sembase
        move.w  d3,d2
        sub.w   (CAM_BASEX).w,d2
        cmpi.w  #CAM_VMAX,d2
        bgt.s   .salto
        cmpi.w  #-CAM_VMAX,d2
        bge.s   .sembase
.salto: moveq   #0,d2
.sembase:
        move.w  d3,(CAM_BASEX).w
        move.b  #2,(CAM_PROP).w
        move.w  d3,d6
        subi.w  #160,d6
        add.w   ($2C,a4),d6
        move.w  (CAM_LX).w,d0
        asr.w   #8,d0
        add.w   d0,d6
        cmpi.b  #2,d5
        bne.s   .limites
        bsr.w   CamCabeX                ; 2P: os dois na vista
        bra.s   .limites

.ninguem:                               ; câmera de roteiro, objeto seguido, arena própria: a do jogo
        add.w   ($5C,a4),d7
        clr.w   (CAM_LY).w
        clr.w   (CAM_SEG).w
        clr.w   (CAM_FICA).w
        clr.w   (CAM_CAI).w
        clr.w   (CAM_MAG).w
        bra.s   .xjogo
.morto: move.w  (CAM_REAL_X).w,d6       ; quem ela seguia morreu: fica onde está até alguém voltar
        move.w  (CAM_REAL_Y).w,d7
        clr.w   (CAM_SEG).w
        clr.w   (CAM_FICA).w
        clr.w   (CAM_CAI).w
        clr.w   (CAM_MAG).w
.xjogo:
        move.b  #1,(CAM_PROP).w
        moveq   #0,d2
; --- prende o alvo nos limites (preso no x: não soma o que o jogador andou)
.limites:
        bsr.w   LimitesX
        cmp.w   d1,d6
        ble.s   .x1
        move.w  d1,d6
        moveq   #0,d2
.x1:    cmp.w   d0,d6
        bge.s   .x2
        move.w  d0,d6
        moveq   #0,d2
.x2:    cmp.w   (CAMMAXY,a5),d7
        ble.s   .y1
        move.w  (CAMMAXY,a5),d7
.y1:    cmp.w   (CAMMINY,a5),d7
        bge.s   .y2
        move.w  (CAMMINY,a5),d7
.y2:
; --- suavização
        tst.b   (CAM_OK).w
        beq.s   .pula
        move.w  (CAMX,a5),d0            ; o jogo (cena, arena, script) mexeu na câmera desde o
        cmp.w   (CAM_REAL_X).w,d0       ; último quadro? a suavização parte de onde ela está
        bne.s   .ressinc
        move.w  (CAMY,a5),d1
        cmp.w   (CAM_REAL_Y).w,d1
        beq.s   .suave
.ressinc:
        move.w  (CAMX,a5),d0
        ext.l   d0
        asl.l   #8,d0
        move.l  d0,(CAM_OX).w
        move.w  (CAMY,a5),d0
        ext.l   d0
        asl.l   #8,d0
        move.l  d0,(CAM_OY).w
.suave:
        cmpi.w  #3,(-$3A24,a5)          ; começo de fase = direto
        blo.s   .pula
        move.w  d6,d0
        move.w  #CAM_PULO_X,d4
        lea     (CAM_OX).w,a3
        bsr.s   Suaviza
        bcs.s   .pula
        move.w  d0,d6
        move.w  d7,d0
        move.w  #CAM_PULO,d4
        moveq   #0,d2
        lea     (CAM_OY).w,a3
        bsr.s   Suaviza
        bcs.s   .pula
        move.w  d0,d7
        bra.s   .aplica
.pula:  move.w  d6,d0                   ; vai direto
        ext.l   d0
        asl.l   #8,d0
        move.l  d0,(CAM_OX).w
        move.w  d7,d0
        ext.l   d0
        asl.l   #8,d0
        move.l  d0,(CAM_OY).w
        move.b  #1,(CAM_OK).w
.aplica:
        move.w  d6,(CAM_SAIDA_X).w
        move.w  d7,(CAM_SAIDA_Y).w
        rts

; a3 = estado 24.8 (long), d0 = alvo (px), d2 = quanto o alvo andou junto com o jogador (px, o estado anda
; igual), d4 = distância (px) a partir da qual vai direto. Sai d0 = posição (px) e o estado atualizado;
; carry ligado = longe demais (o chamador vai direto).
Suaviza:
        move.l  d5,-(sp)
        ext.l   d0
        asl.l   #8,d0                   ; alvo 24.8
        ext.l   d2
        asl.l   #8,d2
        move.l  (a3),d5
        add.l   d2,d5                   ; de onde parte
        sub.l   d5,d0                   ; distância
        move.l  d0,d3
        bpl.s   .abs
        neg.l   d3
.abs:   ext.l   d4
        asl.l   #8,d4
        cmp.l   d4,d3
        bhi.s   .longe
        move.l  d3,d1
        lsr.l   #4,d3                   ; |dist| * CAM_SUAVE / 16
        mulu.w  #CAM_SUAVE,d3
        cmpi.l  #$40,d3                 ; pelo menos 1/4 px por quadro: chega
        bhs.s   .min
        moveq   #$40,d3
.min:   cmp.l   d1,d3                   ; não passa do alvo
        bls.s   .sinal
        move.l  d1,d3
.sinal: tst.l   d0
        bpl.s   .soma
        neg.l   d3
.soma:  add.l   d2,d3                   ; passo total do quadro: no máximo CAM_VMAX
        move.l  #CAM_VMAX<<8,d1
        tst.w   (CAM_AVANCA).w
        beq.s   .teto
        cmpa.w  #CAM_OY&$FFFF,a3
        bne.s   .teto
        move.l  #QUEDA_VMAX<<8,d1
        cmpi.b  #1,(CAM_PASSO).w
        bls.s   .teto
        add.l   d1,d1
.teto:  cmp.l   d1,d3
        ble.s   .m1
        move.l  d1,d3
.m1:    cmpi.l  #-(CAM_VMAX<<8),d3
        bge.s   .m2
        move.l  #-(CAM_VMAX<<8),d3
.m2:    add.l   (a3),d3
        move.l  d3,(a3)
        addi.l  #$80,d3
        asr.l   #8,d3
        move.w  d3,d0
        move.l  (sp)+,d5
        andi    #$FE,ccr                ; carry limpo
        rts
.longe: move.l  (sp)+,d5
        ori     #1,ccr
        rts

; d0 = valor 8.8, d4 = meta, d2 = passo (x CAM_PASSO): d0 mais perto da meta
CamPasso:
        cmpi.b  #1,(CAM_PASSO).w
        bls.s   .um
        add.w   d2,d2
.um:    cmp.w   d4,d0
        beq.s   .fim
        blt.s   .sobe
        sub.w   d2,d0
        bvs.s   .meta
        cmp.w   d4,d0
        bge.s   .fim
.meta:  move.w  d4,d0
        rts
.sobe:  add.w   d2,d0
        bvs.s   .meta
        cmp.w   d4,d0
        bgt.s   .meta
.fim:   rts

; Z = 1 se o jogador a2 está presente e vivo
CamVivo:
        move.w  (4,a2),d0
        andi.w  #$C000,d0
        cmpi.w  #$8000,d0
        rts

; 2P: d6 = x da vista -> dentro do que deixa os dois jogadores inteiros nela
CamCabeX:
        move.l  (CP1+8).w,d0
        asr.l   #8,d0            ; d0 = o da esquerda, d1 = o da direita
        move.l  (CP2+8).w,d1
        asr.l   #8,d1
        cmp.w   d1,d0
        ble.s   .ord
        exg     d0,d1
.ord:   subi.w  #VISTA_LADO,d0          ; x máximo da vista
        add.w   (WS_M).w,d0
        subi.w  #320-VISTA_LADO,d1      ; x mínimo
        sub.w   (WS_M).w,d1
        cmp.w   d0,d1
        ble.s   .cabe
        add.w   d1,d0                   ; longe demais: o meio
        asr.w   #1,d0
        move.w  d0,d6
        rts
.cabe:  cmp.w   d0,d6
        ble.s   .a
        move.w  d0,d6
.a:     cmp.w   d1,d6
        bge.s   .b
        move.w  d1,d6
.b:     rts

; estados no comando que o TabLivre do movimento.asm não tem (lá, o cancelamento de ataque não os usa)
TabCamLivre:
        dc.l    $1F0A48                 ; XPlayer_StartLookUp (1 quadro)
        dc.l    $183E1A, $183BAE        ; Beast agachando, agachado
        dc.l    $1B976C, $1B947C        ; Psylocke
        dc.l    $1979A4, $19777E        ; Wolverine
        dc.l    0

; Um jogador (a2): atualiza o lado em que ele olha (CAM_LADO), a mira (CAM_MIRA: -1 cima, 1 baixo, 2 no
; teleporte do Nightcrawler, 0 nada), se está parado (CAM_PARADO) e há quanto tempo segura cima ou baixo
; (CAM_SEG, CAM_SEGD). Preserva d5-d7/a2-a4.
CamJogador:
        moveq   #0,d3
        move.b  ($9D,a2),d3
        andi.w  #1,d3                   ; 0 = P1, 1 = P2
        lea     (CAM_LADO).w,a3
        adda.w  d3,a3                   ; campos em pares P1/P2
        lea     ($FFC7CA).w,a0          ; g_Pad1Held, g_Pad2Held = -2
        suba.w  d3,a0
        suba.w  d3,a0
        move.w  (a0),d1                 ; d1 = botões seguros
        lea     ($FFC644).w,a0
        move.b  (a0,d3.w),d2            ; d2 = personagem
        ifndef SEM_MOVIMENTO
        exg     a2,a4
        move.l  ($5C,a4),d4
        andi.l  #$FFFFFF,d4
        bsr.w   MvLivre                 ; Z = 1: o jogador está no comando
        exg     a2,a4
        elseif
        cmp.b   d0,d0
        endif
        seq     d4                      ; d4.b = $FF se livre
        lea     TabCamLivre(pc),a0      ; agachar de cada classe e a entrada do olhar para cima: também no comando
        move.l  ($5C,a2),d0
        andi.l  #$FFFFFF,d0
.cada:  cmp.l   (a0)+,d0
        beq.s   .livre
        tst.l   (a0)
        bne.s   .cada
        bra.s   .semlivre
.livre: st      d4
.semlivre:
; lado: livre, escalando, mirando, no dash ou no voo do Magneto
        tst.b   d4
        bne.s   .vira
        btst    #5,($6,a2)              ; escalando
        bne.s   .vira
        ifndef SEM_MOVIMENTO
        move.l  ($5C,a2),d0
        lea     EstadoDash(pc),a0
        cmpa.l  d0,a0
        beq.s   .vira
        endif
        cmpi.b  #6,d2                   ; Magneto: estados de voo próprios
        bne.s   .poder
        ifndef SEM_MOVIMENTO
        move.w  d3,d0
        lsl.w   #4,d0
        lea     (MV_BASE+MV_ATQ).w,a0
        tst.b   (a0,d0.w)
        bne.s   .semvira
        endif
        btst    #6,($7,a2)              ; piscando de dor
        bne.s   .semvira
        bra.s   .vira
.poder: cmpi.b  #1,d2                   ; Cyclops e Gambit viram com a mira carregando
        blo.s   .semvira
        cmpi.b  #2,d2
        bhi.s   .semvira
        btst    #6,d1                   ; A seguro
        beq.s   .semvira
        tst.w   ($9E,a2)
        beq.s   .semvira
.vira:  btst    #4,($2E,a2)             ; spr.flags bit 4: virado para a esquerda
        sne     d0
        move.b  d0,(a3)
.semvira:
; mira
        moveq   #0,d0
        cmpi.b  #1,d2
        blo.s   .mira
        cmpi.b  #3,d2
        bhi.w   .outros
        bne.s   .carga
        btst    #6,($93,a2)             ; +$90 $40: viagem do teleporte
        beq.s   .carga
        bsr.w   .cimabaixo
        cmp.b   (CAM_FICA-CAM_LADO,a3),d0
        beq.s   .viaja
        clr.b   (CAM_FICA-CAM_LADO,a3)  ; soltou no caminho
.viaja: move.b  #1,(CAM_FICAR-CAM_LADO,a3)
        moveq   #2,d0
        bra.s   .poemira
.carga: btst    #6,d1                   ; A
        beq.s   .entre
        cmpi.w  #MIRA_CARGA,($9E,a2)
        blo.s   .entre
        bsr.w   .cimabaixo
        tst.b   d0
        bne.s   .mirando
        move.w  d1,d2
        andi.w  #$000C,d2               ; esquerda/direita: mirou reto, a vista responde na hora
        beq.s   .entre
        bra.s   .mira
.mirando:
        btst    #4,($4,a2)
        sne     (CAM_FICAR-CAM_LADO,a3)
        bra.s   .mira
.entre: bsr.w   .guardada               ; entre um disparo e o próximo
.mira:  move.b  d0,(CAM_FICA-CAM_LADO,a3)
.poemira:                               ; sem mira: caindo com baixo seguro vale como mira para baixo (v0.18)
        move.b  (CAM_MAG-CAM_LADO,a3),d2
        andi.b  #$CF,d2
        btst    #4,(CAM_MAG-CAM_LADO,a3)
        beq.s   .qb0
        bset    #5,d2                   ; 5 = no quadro anterior
.qb0:   tst.b   d0
        bne.s   .qb1
        btst    #1,d1                   ; baixo (diagonal também)
        beq.s   .qb1
        btst    #4,($4,a2)              ; no ar
        beq.s   .qb1
        btst    #5,($6,a2)              ; escalando
        bne.s   .qb1
        tst.w   ($18,a2)                ; caindo
        ble.s   .qb1
        move.l  ($5C,a2),d3
        andi.l  #$FFFFFF,d3
        cmpi.l  #$1F2572,d3             ; queda lenta de roteiro: como era
        beq.s   .qb1
        cmpi.l  #$19767C,d3             ; investida do Wolverine: é golpe, vale a do agachado
        beq.s   .qb1
        cmpi.l  #$004ECA,d3
        beq.s   .qb1
        moveq   #1,d0
        bset    #4,d2
.qb1:   move.b  d2,(CAM_MAG-CAM_LADO,a3)
        move.b  d0,(CAM_MIRA-CAM_LADO,a3)
; parado segurando cima ou baixo
        moveq   #0,d2
        btst    #4,($4,a2)              ; +4 $1000: no ar
        beq.w   .chao
        btst    #5,($6,a2)
        bne.s   .naocai
        move.l  ($5C,a2),d0
        andi.l  #$FFFFFF,d0
        cmpi.l  #$1F2572,d0             ; queda lenta de roteiro (CloneA2, piso da AvalonA2): como era
        beq.s   .naocai
        cmpi.w  #QUEDA_VY,($18,a2)
        blt.s   .naocai
        move.b  (CAM_CAI-CAM_LADO,a3),d0
        add.b   (CAM_PASSO).w,d0
        bcc.s   .cai
        moveq   #-1,d0
.cai:   move.b  d0,(CAM_CAI-CAM_LADO,a3)
        bra.s   .noar
.naocai:
        clr.b   (CAM_CAI-CAM_LADO,a3)
.noar:
        move.l  ($5C,a2),d0             ; só a investida do Wolverine, que sai do chão, conta como ataque parado
        andi.l  #$FFFFFF,d0
        cmpi.l  #$19767C,d0
        beq.s   .ataque
        cmpi.l  #$004ECA,d0             ; fim da animação dela
        beq.s   .ataque
        bra.s   .semparar
.chao:  tst.b   (CAM_CAI-CAM_LADO,a3)
        bne.s   .pousou
        btst    #5,(CAM_MAG-CAM_LADO,a3) ; caía com baixo seguro (a vista já estava embaixo)
        beq.s   .pisado
.pousou:
        clr.b   (CAM_CAI-CAM_LADO,a3)
        bsr.w   .cimabaixo
        cmpi.b  #1,d0
        bne.s   .pisado                 ; pousou com baixo preso: emenda no olhar para baixo
        move.b  d0,(CAM_SEGD-CAM_LADO,a3)
        move.b  d0,(CAM_PARADO-CAM_LADO,a3)
        move.b  #LOOK_ESPERA_B,(CAM_SEG-CAM_LADO,a3)
.pisado:
        btst    #5,($6,a2)
        bne.s   .semparar
        tst.b   d4
        beq.s   .ataque
        tst.w   ($16,a2)
        beq.s   .para
        move.w  d1,d0                   ; ainda desliza do ataque, sem andar: continua como estava
        andi.w  #$000C,d0
        bne.s   .semparar
        move.b  (CAM_PARADO-CAM_LADO,a3),d2
        bra.s   .semparar
.para:  moveq   #1,d2
        bra.s   .semparar
.ataque:                                ; fora do comando no chão (soco, tiro, poder): continua parado se estava,
        ifndef SEM_MOVIMENTO            ; e o olhar que já valia fica; o que ainda contava recomeça
        move.l  ($5C,a2),d0
        lea     EstadoDash(pc),a0
        cmpa.l  d0,a0
        beq.s   .semparar
        endif
        move.b  (CAM_PARADO-CAM_LADO,a3),d2
        beq.s   .semparar
        moveq   #LOOK_ESPERA,d0         ; contagem que ainda não chegou ao limite da direção recomeça
        tst.b   (CAM_SEGD-CAM_LADO,a3)
        bmi.s   .aesp
        moveq   #LOOK_ESPERA_B,d0
.aesp:  cmp.b   (CAM_SEG-CAM_LADO,a3),d0
        bhi.s   .solta
.semparar:
        move.b  d2,(CAM_PARADO-CAM_LADO,a3)
        beq.s   .solta
        bsr.w   .cimabaixo
        tst.b   d0
        beq.s   .solta
        cmp.b   (CAM_SEGD-CAM_LADO,a3),d0
        beq.s   .conta
        clr.b   (CAM_SEG-CAM_LADO,a3)   ; trocou de direção: conta de novo
.conta: move.b  d0,(CAM_SEGD-CAM_LADO,a3)
        move.b  (CAM_SEG-CAM_LADO,a3),d0
        add.b   (CAM_PASSO).w,d0
        moveq   #LOOK_ESPERA,d3
        tst.b   (CAM_SEGD-CAM_LADO,a3)
        bmi.s   .esp
        moveq   #LOOK_ESPERA_B,d3
.esp:   cmp.b   d3,d0
        bls.s   .grava
        move.b  d3,d0
.grava: move.b  d0,(CAM_SEG-CAM_LADO,a3)
        rts
.solta: clr.b   (CAM_SEG-CAM_LADO,a3)
        rts
; Magneto (v0.18): A ou B seguro por MAG_ESPERA quadros com uma direção = mira (no chão, baixo é o agachado);
; voando, a câmera vai para a última direção vertical do voo e fica lá até ele voar para outra
.outros:
        cmpi.b  #6,d2
        bne.w   .mira                   ; Beast, Psylocke, Wolverine: sem mira
        move.b  (CAM_MAG-CAM_LADO,a3),d3
        move.w  d1,d2
        andi.w  #$0050,d2               ; A ou B
        beq.s   .mg0
        move.b  d3,d2
        andi.b  #$0F,d2
        cmpi.b  #MAG_ESPERA,d2
        bhs.s   .mg1
        addq.b  #1,d3
        bra.s   .mg1
.mg0:   andi.b  #$F0,d3
.mg1:   btst    #4,($4,a2)              ; voando: no ar com o C do voo (MAG_ARMADO, objeto +$E0)
        beq.s   .mgsv
        tst.b   ($E0,a2)
        beq.s   .mgsv
        move.w  d1,d2
        andi.w  #$0050,d2               ; com A ou B a direção não muda o voo guardado
        bne.s   .mgv
        move.w  d1,d2
        andi.w  #$000F,d2
        beq.s   .mgv                    ; soltou o direcional: fica a guardada
        andi.b  #$3F,d3
        bsr.w   .cimabaixo
        tst.b   d0
        beq.s   .mgv
        bmi.s   .mgc
        bset    #6,d3
        bra.s   .mgv
.mgc:   bset    #7,d3
        bra.s   .mgv
.mgsv:  andi.b  #$3F,d3                 ; pousou ou caiu: o voo acabou
.mgv:   move.b  d3,(CAM_MAG-CAM_LADO,a3)
        move.b  d3,d2
        andi.b  #$0F,d2
        cmpi.b  #MAG_ESPERA,d2
        blo.s   .mgvoo
        move.w  d1,d2
        andi.w  #$000F,d2
        beq.s   .mgvoo
        bsr.w   .cimabaixo
        cmpi.b  #1,d0
        bne.s   .mgmira
        btst    #4,($4,a2)
        bne.s   .mgmira
        moveq   #0,d0                   ; agachado: a regra do agachado
        bra.w   .entre
.mgmira:
        tst.b   d0
        beq.w   .mira                   ; mirou reto: a vista responde na hora
        bra.w   .mirando
.mgvoo: moveq   #0,d0
        btst    #4,($4,a2)
        beq.w   .entre
        tst.b   ($E0,a2)
        beq.w   .entre
        btst    #7,d3
        beq.s   .mgv2
        moveq   #-1,d0
.mgv2:  btst    #6,d3
        beq.s   .mgv3
        moveq   #1,d0
.mgv3:  tst.b   d0
        beq.w   .entre
        clr.b   (CAM_FICA-CAM_LADO,a3)  ; a do voo não fica guardada depois do pouso
        bra.w   .poemira
; mira guardada: d0 = CAM_FICA enquanto a direção dela estiver presa; 0 = acabou (soltou, mudou, andou, pulou)
.guardada:
        bsr.s   .cimabaixo
        tst.b   d0
        beq.s   .acabou
        cmp.b   (CAM_FICA-CAM_LADO,a3),d0
        bne.s   .acabou
        btst    #4,($4,a2)              ; no ar: só a que foi feita no ar
        beq.s   .gchao
        tst.b   (CAM_FICAR-CAM_LADO,a3)
        beq.s   .acabou
        rts
.gchao: clr.b   (CAM_FICAR-CAM_LADO,a3)
        btst    #6,d1                   ; já carrega o próximo
        bne.s   .gfica
        tst.b   d4                      ; ainda no disparo
        beq.s   .gfica
        move.w  d1,d2
        andi.w  #$000C,d2
        beq.s   .gfica
        tst.w   ($16,a2)                ; andando
        bne.s   .acabou
.gfica: rts
.acabou:
        clr.b   (CAM_FICA-CAM_LADO,a3)
        moveq   #0,d0
        rts
.cimabaixo:                             ; d1 = botões: d0 = -1 cima, 1 baixo, 0 nada
        moveq   #-1,d0
        btst    #0,d1
        bne.s   .cb
        moveq   #1,d0
        btst    #1,d1
        bne.s   .cb
        moveq   #0,d0
.cb:    rts

; Look-ahead y: d5 = 1/2 jogadores, a2 = jogador (1P), a4 = câmera, d7 = y do jogo. Atualiza CAM_LY.
; CAM_VOLTA = passo com que ele volta depois de cada tipo.
CamOlharY:
        clr.w   (CAM_AVANCA).w
        btst    #1,($4B,a4)             ; eixo travado: nada
        bne.w   .trava
; a mira e o olhar de quem conta: d0 = mira, d1 = olhar parado
        lea     (CAM_LADO).w,a3
        cmpi.b  #2,d5
        beq.s   .dois
        moveq   #0,d3
        move.b  ($9D,a2),d3
        andi.w  #1,d3
        adda.w  d3,a3
        move.b  (CAM_MIRA-CAM_LADO,a3),d0
        bsr.w   .olhar
        bra.s   .escolhe
.dois:  move.b  (CAM_MIRA-CAM_LADO,a3),d0
        move.b  (CAM_MIRA-CAM_LADO+1,a3),d1
        cmpi.b  #2,d0                   ; um no teleporte: vale a mira do outro, se houver
        bne.s   .t1
        tst.b   d1
        beq.s   .tj
        move.b  d1,d0
        bra.s   .tj
.t1:    cmpi.b  #2,d1
        bne.s   .t2
        tst.b   d0
        bne.s   .tj
        move.b  d1,d0
        bra.s   .tj
.t2:    tst.b   d0
        beq.s   .t3
        tst.b   d1
        beq.s   .tj
        cmp.b   d0,d1                   ; um para cima e um para baixo: entre os dois
        beq.s   .tj
        moveq   #0,d0
        bra.w   .neutromira
.t3:    move.b  d1,d0
.tj:    move.b  d0,d2
        moveq   #0,d1
        tst.b   (CAM_PARADO-CAM_LADO,a3) ; olhar: só com os dois parados
        beq.s   .semolhar
        tst.b   (CAM_PARADO-CAM_LADO+1,a3)
        beq.s   .semolhar
        bsr.w   .olhar
        move.b  d1,d3
        addq.l  #1,a3
        bsr.w   .olhar
        add.b   d3,d1                   ; opostos se anulam; iguais = 2 ou -2
.semolhar:
        move.b  d2,d0
.escolhe:
        tst.b   d0
        beq.s   .semmira
        cmpi.b  #2,d0
        beq.w   .fim                    ; teleporte: fica como está até ele chegar
        cmpi.b  #1,d5                   ; 1P caindo com baixo numa queda longa: a da queda longa, que mostra mais
        bne.s   .esc2
        btst    #4,(CAM_MAG-CAM_LADO,a3)
        beq.s   .esc2
        cmpi.b  #QUEDA_CURTA,(CAM_CAI-CAM_LADO,a3)
        bhi.s   .semmira
.esc2:  move.w  #LOOK_MIRA_VEL,d2
        bra.w   .olha
.semmira:
        tst.b   d1                      ; olhar que vale (na investida do Wolverine, também no ar)
        bne.w   .parado
        cmpi.b  #1,d5
        beq.s   .so
        move.b  (CAM_CAI).w,d0          ; 2P: só a queda longa, com os dois caindo
        cmp.b   (CAM_CAI+1).w,d0
        bls.s   .q2
        move.b  (CAM_CAI+1).w,d0
.q2:    move.w  (CP1+$18).w,d4
        cmp.w   (CP2+$18).w,d4
        ble.s   .q3
        move.w  (CP2+$18).w,d4
.q3:    cmpi.b  #QUEDA_CURTA,d0
        bhi.s   .longa
        bra.w   .parado
.so:    move.b  (CAM_CAI-CAM_LADO,a3),d0
        move.w  ($18,a2),d4
        cmpi.b  #QUEDA_CURTA,d0
        bls.s   .curta
; queda longa: d0 = quadros, d4 = vy (o mais lento). A vista desce até o pé do mais alto chegar a QUEDA_PE, e a
; câmera anda à frente o que a suavização a atrasaria
.longa: andi.w  #$FF,d0
        subi.w  #QUEDA_CURTA,d0
        cmpi.w  #QUEDA_ENTRA,d0
        bls.s   .q4
        moveq   #QUEDA_ENTRA,d0
.q4:    mulu.w  d4,d0                   ; vy * rampa
        divu.w  #QUEDA_ENTRA,d0
        mulu.w  #16-CAM_SUAVE,d0
        divu.w  #CAM_SUAVE,d0
        lsr.w   #8,d0
        cmpi.b  #1,(CAM_PASSO).w
        bls.s   .q5
        add.w   d0,d0
.q5:    addq.w  #1,d0                   ; nunca 0: marca a queda longa
        move.w  d0,(CAM_AVANCA).w
        bsr.w   .extremos
        move.w  d1,d4
        subi.w  #QUEDA_PE,d4
        move.w  (CAMMAXY,a5),d1
        sub.w   d7,d1
        cmp.w   d1,d4
        ble.s   .q6
        move.w  d1,d4
.q6:    tst.w   d4
        bpl.s   .q7
        moveq   #0,d4
.q7:    cmpi.w  #126,d4                 ; cabe em 8.8
        ble.s   .q8
        moveq   #126,d4
.q8:    asl.w   #8,d4
        move.w  #QUEDA_VEL,d2
        move.w  (CAM_LY).w,d0
        bsr.w   CamPasso
        move.w  d0,(CAM_LY).w
        bmi.s   .q9
        ext.l   d0
        divu.w  #QUEDA_VOLTA,d0
        cmpi.w  #LOOK_Y_VEL/2,d0
        bls.s   .q9
        move.w  d0,(CAM_VOLTA).w
.q9:    rts
.curta: move.w  ($18,a2),d0             ; vy: antecipação de queda e subida (1P)
        move.w  #LOOK_QUEDA<<8,d4
        cmpi.w  #LOOK_VY,d0
        bge.s   .antecipa
        move.w  #-LOOK_SUBIDA<<8,d4
        cmpi.w  #-LOOK_VY,d0
        bgt.s   .parado
.antecipa:
        move.w  #LOOK_Y_VEL,d2
        cmp.w   (CAM_VOLTA).w,d2        ; ainda voltando da mira: na velocidade dela
        bhs.s   .ant2
        move.w  (CAM_VOLTA).w,d2
.ant2:  move.w  (CAM_LY).w,d0
        bsr.w   CamPasso
        move.w  d0,(CAM_LY).w
        cmp.w   d4,d0
        bne.s   .fim
        move.w  #LOOK_Y_VEL/2,(CAM_VOLTA).w
.fim:   rts
.parado:
        move.b  d1,d0
        beq.s   .neutro
        move.w  #LOOK_SEGURA_VEL,d2
; d0 = direção, d2 = passo: até LOOK_Y, enquanto todos couberem na vista e nos limites
.olha:  move.w  d2,(CAM_VOLTA).w
        bsr.w   .extremos               ; d1 = pé mais alto, d3 = pé mais baixo (y na vista neutra)
        tst.b   d0
        bmi.s   .cima
        move.w  d1,d4
        subi.w  #VISTA_PE_MIN,d4        ; para baixo: o de cima fica na vista
        move.b  (CAM_MAG).w,d2          ; caindo com baixo (v0.18): o pé não passa de QUEDA_PE (cabeça inteira)
        or.b    (CAM_MAG+1).w,d2
        btst    #4,d2
        beq.s   .ob1
        subi.w  #QUEDA_PE-VISTA_PE_MIN,d4
.ob1:
        move.w  (CAMMAXY,a5),d1
        sub.w   d7,d1
        bsr.s   .menor
        bra.s   .vai
.cima:  move.w  #VISTA_PE_MAX,d4        ; para cima: o de baixo fica na vista
        sub.w   d3,d4
        move.w  d7,d1
        sub.w   (CAMMINY,a5),d1
        bsr.s   .menor
        neg.w   d4
.vai:   asl.w   #8,d4
        move.w  (CAM_LY).w,d0
        bsr.w   CamPasso
        move.w  d0,(CAM_LY).w
        rts
.neutromira:
        move.w  #LOOK_MIRA_VEL,(CAM_VOLTA).w
.neutro:
        moveq   #0,d4
        move.w  (CAM_VOLTA).w,d2
        bne.s   .n1
        move.w  #LOOK_Y_VEL/2,d2
.n1:    move.w  (CAM_LY).w,d0
        bsr.w   CamPasso
        move.w  d0,(CAM_LY).w
        bne.s   .fim
        move.w  #LOOK_Y_VEL/2,(CAM_VOLTA).w
        rts
.trava: move.w  #LOOK_SEGURA_VEL,(CAM_VOLTA).w
        bra.s   .neutro

.menor: cmp.w   d1,d4                   ; d4 = min(d4, d1, LOOK_Y), no mínimo 0
        ble.s   .me1
        move.w  d1,d4
.me1:   cmpi.w  #LOOK_Y,d4
        ble.s   .me2
        moveq   #LOOK_Y,d4
.me2:   tst.w   d4
        bpl.s   .me3
        moveq   #0,d4
.me3:   rts

.olhar: moveq   #0,d1                   ; a3 = campos do jogador: d1 = direção do olhar parado
        move.b  (CAM_SEGD-CAM_LADO,a3),d1
        bmi.s   .olc
        cmpi.b  #LOOK_ESPERA_B,(CAM_SEG-CAM_LADO,a3)
        bhs.s   .ol
        moveq   #0,d1
        bra.s   .ol
.olc:   cmpi.b  #LOOK_ESPERA,(CAM_SEG-CAM_LADO,a3)
        bhs.s   .ol
        moveq   #0,d1
.ol:    rts

.extremos:
        move.l  ($C,a2),d1
        asr.l   #8,d1
        move.w  d1,d3
        cmpi.b  #2,d5
        bne.s   .e2
        move.l  (CP2+$C).w,d3
        asr.l   #8,d3            ; a2 = P1
        cmp.w   d1,d3
        bge.s   .e2
        exg     d1,d3
.e2:    sub.w   d7,d1
        sub.w   d7,d3
        rts
        fimnovo
        endif

; ---------------------------------------------------------------------------
; Map_StreamColumns ($15F1F8) e Map_StreamRows desenham uma por uma todas as colunas e linhas entre o que já
; está no plano e a rolagem, com as interrupções desligadas. Num salto grande (teleporte, volta, câmera que
; sai de um roteiro) são centenas, e o plano só guarda 64 x 32: aqui o ponto de partida vem para perto da
; rolagem e só o que cabe no plano é desenhado.
; A rolagem é presa ao mapa antes da conta: a arena do chefe da CloneA5 abre em 2P com lixo na câmera (o jogo
; original também: g_SceneVar3B22 ainda sem valor, y = 27284) e o ponto de partida caía fora do mapa. Ali o limite
; do Map_StreamRows (g_FgMapExtraH - y) é negativo, o dbra dá a volta e ele desenha 62 mil linhas (até 64 s).
SM_LONGEX       equ     704             ; px: 64 colunas + a folga da vista larga, com sobra
SM_LONGEY       equ     384             ; px: 32 linhas + folga (g_ScrollResync soma $100 de propósito: não chega)
        hook    $15F1FC, SaltoStream, 8 ; movea.l g_FgBlockMap,a4 / movea.l g_FgBlockDefs,a2
        novo
SaltoStream:
        lea     ($FFC736).w,a4          ; g_FgStreamX
        move.w  (-$3A5E,a5),d2          ; g_FgMapExtraW = mapa - 512
        addi.w  #512-320,d2             ; maior rolagem que o mapa tem
        move.w  ($FFC73E).w,d0          ; g_FgScrollX
        move.w  #SM_LONGEX,d1
        bsr.s   .perto
        lea     ($FFC734).w,a4          ; g_FgStreamY
        move.w  (-$3A60,a5),d2          ; g_FgMapExtraH = mapa - 256
        addi.w  #256-224,d2
        move.w  ($FFC73C).w,d0          ; g_FgScrollY
        move.w  #SM_LONGEY,d1
        bsr.s   .perto
        movea.l (-$3A84,a5),a4
        movea.l (-$3AA6,a5),a2
        rts
.perto: cmp.w   d2,d0                   ; d0 = rolagem, presa a 0..d2
        ble.s   .dentro
        move.w  d2,d0
.dentro: tst.w  d0
        bpl.s   .conta
        moveq   #0,d0
.conta: move.w  (a4),d2
        sub.w   d0,d2                   ; d2 = desenhado - rolagem
        bmi.s   .atras
        cmp.w   d1,d2
        bls.s   .ok
        add.w   d1,d0
        bra.s   .poe
.atras: neg.w   d2
        cmp.w   d1,d2
        bls.s   .ok
        sub.w   d1,d0
.poe:   move.w  (a4),d2                 ; mesma fase de 8 px
        andi.w  #7,d2
        andi.w  #-8,d0
        or.w    d2,d0
        move.w  d0,(a4)
.ok:    rts
        fimnovo

; ---------------------------------------------------------------------------
; Telas fixas no Wide (acabamento do passo 4): nas faixas de 40 px de cada lado o plano dava a volta
; (o rosto do Xavier na Cerebro). Agora cada faixa mostra as 5 colunas da borda da imagem 4:3
; espelhadas (bit de espelho horizontal, ordem invertida), nos planos A e B, como se a moldura
; continuasse. Roda no fio principal, na entrada da espera do VBlank (NovoWaitVBlank, main.asm), com
; a V-int mascarada linha a linha (ela muda o endereço da VDP). Um plano por quadro (A nos pares, B nos
; ímpares das chamadas): ~14 mil ciclos; a imagem nova chega às faixas em até 2 quadros. Nas telas fora das fases,
; sprites que caem só nas faixas somem (y = 0). Cena fora da tabela ou rolagem por linha: nada.
FX_CENA         equ     $FFCC64         ; g_SceneIndex
FX_PLANO_A      equ     $E000
FX_PLANO_B      equ     $0000
FX_HSCROLL      equ     $F400
FX_ESPELHO      equ     $0800           ; bit de espelho horizontal da célula
FX_VAZIO        equ     $F420/32        ; célula do tile vazio das faixas pretas ($7A1)

        novo
EspelhoFaixas:
        tst.b   (WS_WIDE).w
        beq.w   .fora
        movem.l d0-d7/a0-a3,-(sp)
        move.w  (FX_CENA).l,d0
        cmpi.w  #TabFixaFim-TabFixa-1,d0
        bhi.w   .sai
        lea     TabFixa(pc),a0
        move.b  (a0,d0.w),d0
        beq.w   .sai
        ext.w   d0
        move.w  d0,-(sp)
        cmpi.w  #2,d0
        beq.s   .tipo
        bsr.w   EscondeFaixa            ; 1/3 = tela fora das fases; 2 = sala de 320 px (sprites ficam)
.tipo:  movea.w (sp)+,a0                ; a0 = tipo (3: faixas pretas, em vez do espelho)
.plano: lea     ($C00004).l,a2
        lea     ($C00000).l,a3
        move.w  #FX_PLANO_A,d7
        move.w  #FX_HSCROLL,d0
        addq.b  #1,(FX_VEZ).w           ; alterna por chamada (a paridade do VBlank não serve: com o laço
        btst    #0,(FX_VEZ).w           ; a cada 2 VBlanks um plano ficaria sempre de fora)
        beq.s   .a
        move.w  #FX_PLANO_B,d7
        addq.w  #2,d0
.a:     move.w  sr,-(sp)
        ori.w   #$0700,sr
        move.w  #$8F02,(a2)             ; autoincremento 2 (o jogo já usa; garante)
        cmpa.w  #3,a0
        bne.s   .le
        move.l  #$74200003,(a2)         ; tipo 3: tile FX_VAZIO ($F420) zerado; o jogo pode ter deixado algo
        moveq   #15,d1                  ; ali (e o tile 0 tem lixo nessas telas)
.zt:    move.w  #0,(a3)
        dbra    d1,.zt
        move.w  #FX_HSCROLL,d0
        btst    #0,(FX_VEZ).w
        beq.s   .le
        addq.w  #2,d0
.le:    bsr.w   CmdLe
        move.l  d0,(a2)
        move.w  (a3),d0                 ; rolagem do plano na linha 0
        move.w  (sp)+,sr
        neg.w   d0
        andi.w  #$1FF,d0
        lsr.w   #3,d0                   ; c0: primeira coluna da imagem 4:3
        move.w  d0,d6
        lea     -10(sp),sp              ; buffer de 5 palavras
        moveq   #31,d3                  ; 32 linhas do plano 64x32
.linha: move.w  sr,-(sp)
        ori.w   #$0700,sr
        move.w  d6,d5                   ; esquerda: colunas c0..c0+4 -> c0-5..c0-1
        lea     2(sp),a1
        bsr.s   PegaSeg
        move.w  d6,d5
        subq.w  #5,d5
        andi.w  #63,d5
        bsr.s   EscreveSeg
        move.w  d6,d5                   ; direita: c0+35..c0+39 -> c0+40..c0+44
        addi.w  #35,d5
        andi.w  #63,d5
        lea     2(sp),a1
        bsr.s   PegaSeg
        move.w  d6,d5
        addi.w  #40,d5
        andi.w  #63,d5
        bsr.s   EscreveSeg
        move.w  (sp)+,sr
        addi.w  #128,d7                 ; próxima linha (64 células x 2 bytes)
        dbra    d3,.linha
        lea     10(sp),sp
.sai:   movem.l (sp)+,d0-d7/a0-a3
.fora:  rts

; Tipo 3 (FinalText e créditos): 5 células FX_VAZIO (o EscreveSeg troca o bit de espelho de volta), tile
; todo de cor 0 nos dois planos: a faixa mostra a cor de fundo (CRAM 0 = preto nessas telas). O tile fica
; em $F420, na tabela de rolagem H, que nessas telas (rolagem de tela inteira) só usa $F400-$F403.
PegaSeg:
        cmpa.w  #3,a0
        bne.s   LeSeg
        moveq   #4,d4
.z:     move.w  #FX_VAZIO+FX_ESPELHO,(a1)+
        dbra    d4,.z
        rts

; Lê 5 células da linha d7, a partir da coluna d5 (dá a volta na 63), para (a1)+
LeSeg:  moveq   #4,d4
        bsr.s   .end
.l:     move.w  (a3),(a1)+
        addq.w  #1,d5
        andi.w  #63,d5
        bne.s   .n
        bsr.s   .end
.n:     dbra    d4,.l
        rts
.end:   move.w  d5,d0
        add.w   d0,d0
        add.w   d7,d0
        bsr.s   CmdLe
        move.l  d0,(a2)
        rts

; Escreve as 5 células lidas (a1 no fim do buffer) em ordem invertida e espelhadas, a partir da coluna d5
EscreveSeg:
        moveq   #4,d4
        bsr.s   .end
.l:     move.w  -(a1),d1
        eori.w  #FX_ESPELHO,d1
        move.w  d1,(a3)
        addq.w  #1,d5
        andi.w  #63,d5
        bne.s   .n
        bsr.s   .end
.n:     dbra    d4,.l
        rts
.end:   move.w  d5,d0
        add.w   d0,d0
        add.w   d7,d0
        bsr.s   CmdLe
        ori.l   #$40000000,d0
        move.l  d0,(a2)
        rts

; d0.w = endereço da VRAM -> d0.l = comando de leitura
CmdLe:  move.w  d0,d2
        rol.w   #2,d2
        andi.w  #3,d2
        andi.w  #$3FFF,d0
        swap    d0
        move.w  d2,d0
        rts

; Tabela de sprites da RAM (g_SpriteTable): some quem fica inteiro numa faixa (x de hardware 88..127
; à esquerda, 448..487 à direita). x < 88 não aparece nem no Wide (e x = 0 é máscara de linha: fica).
EscondeFaixa:
        lea     ($FFE226).l,a0
        movea.l a0,a1
        moveq   #79,d1
.lp:    move.w  (6,a1),d0
        andi.w  #$1FF,d0
        cmpi.w  #448,d0
        bhs.s   .dir
        moveq   #0,d2
        move.b  (2,a1),d2               ; tamanho: bits 2-3 = largura - 1 (células)
        andi.w  #$0C,d2
        add.w   d2,d2                   ; (largura - 1) * 8
        add.w   d2,d0
        addq.w  #8,d0                   ; borda direita
        cmpi.w  #88,d0
        bls.s   .ok
        cmpi.w  #128,d0
        bhi.s   .ok
        bra.s   .some
.dir:   cmpi.w  #488,d0
        bhs.s   .ok
.some:  clr.w   (a1)
.ok:    moveq   #0,d0
        move.b  (3,a1),d0
        andi.b  #$7F,d0
        beq.s   .sai
        lsl.w   #3,d0
        lea     (a0,d0.w),a1
        dbra    d1,.lp
.sai:   rts

; Por cena (g_SceneIndex): 0 = fase (nada), 1 = tela fixa fora das fases, 2 = sala de 320 px
TabFixa:
        dc.b    0,1,0,1,0,1,0,0,1,0,1,0,1,2,1,0,1,0,1,0   ; 0-19 (13 AvalonA2; 15 AvalonA3 não: 384 px, o Wide
                                                          ; mostra 32 px de fase de verdade e só 8 dando a volta)
        dc.b    1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0   ; 20-39
        dc.b    1,0,1,0,3,3,1,1,1                         ; 40-48 (44 FinalText e 45 créditos: faixas pretas)
TabFixaFim:
        align   2
        fimnovo

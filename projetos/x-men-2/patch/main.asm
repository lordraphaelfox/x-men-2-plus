; X-Men 2 Plus: patch em assembly (asl, sintaxe Motorola) aplicado sobre a ROM original.
; Montar:  python ferramentas\mdpatch.py projetos\x-men-2 [--testar]
; Macros (ferramentas/asm/md.inc): hook, hookjmp, remendo/fimremendo, novo/fimnovo.
; Mapa do jogo: projetos/x-men-2/NOTAS.md (nomes da xmen2disasm, MIT, crabsmack).

        include "simbolos.inc"          ; nomes dados no Ghidra (mdghidra.py <jogo> simbolos)

; ---------------------------------------------------------------------------
; Configuração (escolhas de ritmo)
; ---------------------------------------------------------------------------

; Passadas de lógica por segundo com dois jogadores vivos: 60 (Plus) ou 30 (original).
; O ritmo de JOGO é o mesmo nos dois: o original anda 2 passos a cada 2 VBlanks
; (g_TwoPlayerStep = 1); com 60 anda 1 passo por VBlank, como em 1P. Com passo 0 todo
; leitor do passo duplo (152 funções na disasm) toma o caminho do 1P: nada fica pela metade.
PASSADAS_2P     equ     60

; Com PASSADAS_2P = 60: quando duas passadas 2P seguidas não cabem num quadro (CPU a 100%
; em fase pesada; uma só é carregamento pontual), volta ao passo duplo do original (30 x 2) por SEGURA_PASSO passadas, para o
; jogo não ficar mais lento que o original; depois tenta 60 de novo. 0 = nunca volta.
SEGURA_PASSO    equ     90              ; passadas de passo duplo (90 = 3 s a 30/s; máx. 127)

; --- Passo 2: ajustes fáceis (valores de sensação) ---
CARGA_CYCLOPS   equ     2               ; medidor de carga do Cyclops: x por passo (1 = original)
CARGA_GAMBIT    equ     2               ; medidor de carga do Gambit: x por passo (1 = original)
GRAV_PSYLOCKE   equ     $41             ; gravidade do pulo segurado (registro +$E); original $51
GRAV_MAGNETO    equ     $1C             ; original $23
GRAV_GAMBIT     equ     $38             ; original $46
PSYLOCKE_ESPADA equ     3               ; força da espada (registro +0 e +4); original 2
BEAST_DANO      equ     2               ; multiplica a força dos 8 ataques do Beast; original 1
WOLV_REGEN      equ     225             ; quadros entre ganhos de vida do Wolverine; original 900 (4x)
                                        ; o limite (só abaixo de 3 barras, $300) é o do original
DNA_GRANDE      equ     4               ; barras do DNA grande (XPowerPlus); original 3
DNA_CHEIO_VIDA  equ     1               ; vidas extras do DNA de vida cheia (MondoPlus); original 0
VIDAS_MAX       equ     99              ; teto das vidas (o mesmo da trapaça de 99 vidas)
TUSK_VIDA       equ     15              ; vida do Tusk; original 30
PORTA_ABERTA    equ     150             ; quadros que cada choque deixa a porta elétrica aberta; original 60

; --- Passo 3: poderes (valores de sensação) ---
; Vista: a largura agora é de runtime (passo 4, wide.asm): -M .. 320 + M em relação a g_CameraX,
; M = 0 no núcleo normal e 40 no Wide (WS_NEGM, WSV_DIR). Só a altura é fixa.
VISTA_ALT       equ     224
RAIO_SPR_MAX    equ     68              ; o raio para de pôr peças com a tabela de sprites neste ponto
                                        ; (de 80; o original enchia até 80): sobra para quem desenha depois
RAIO_ALCANCE    equ     440             ; px que as listas do raio cobrem (patch/gerar_raio.py; rodar
                                        ; de novo se mudar); o raio para antes, na parede ou na borda da vista
VOO_VEL         equ     $280            ; Magneto voando: velocidade reta (1/256 px por quadro; $280 = 2,5 px)
VOO_DIAG        equ     $1C4            ; na diagonal (~0,7 da reta)
VOO_ACEL        equ     $40             ; quanto a velocidade muda por quadro até chegar lá
VOO_TETO        equ     64              ; px: o pé não sobe acima de g_CamMinY + isto (topo da fase)
VOO_BORDA       equ     16              ; px: não passa das bordas laterais da fase
BOLA_VEL        equ     $200            ; bola do Magneto (bomba de fluxo): velocidade; original $200 = 2 px/quadro
BOLA_BORDA      equ     8               ; px: a bola estoura a esta distância da borda da vista (original: 45 quadros)
NC_PRESO        equ     8               ; quadros com o meio do corpo dentro de bloco sólido até voltar
NC_MEIO         equ     24              ; px acima do pé onde se testa "dentro da parede"
NC_FORA         equ     60              ; quadros fora da vista da câmera até voltar
NC_FOLGAY       equ     16              ; px abaixo da vista que o meio do corpo ainda conta como à vista
NC_FUNDO        equ     32              ; px abaixo do fundo da fase (g_CamMaxY + 224) = saiu do mapa
GAMBIT_ESPERA   equ     $ED5            ; chance da animação de espera, em 4096 por fim de animação parado
                                        ; (o número que o port do crabsmack escolheu); original $1B58 = nunca

; RAM do mod (ver NOTAS.md, "RAM do mod")
MOD_SEGURA      equ     $FFC7C7         ; byte: bit 7 = a última passada estourou;
                                        ; bits 0-6 = passadas que ainda ficam em passo duplo

; ---------------------------------------------------------------------------
; Passo 1: 2P a 60 passadas/s, adaptativo
; ---------------------------------------------------------------------------
; Level_FrameLoop $1FA16A: move.b g_PlayersAlive,d0 / cmpi.w #2,d0 / seq.b d3 / neg.b d3
; (12 bytes; segue move.b d3,g_TwoPlayerStep). Com d3 = 0 o laço não espera o 2º
; VBlank ($1FA6C0) e todos os "passo ? 2 : 1" valem 1. PlayerSelect_Run herda o passo.
; No fim da passada ($1FA6AE) g_FrameTick ligado = a V-int veio durante o grosso da
; passada (o laço zera g_FrameTick antes da entrada e dos objetos): a passada estourou.
        if      PASSADAS_2P = 60
        hook    $1FA16A, PassoInicio, 12
        hook    $1FA6AE, PassoFim, 6
        novo
PassoInicio:
        move.b  (-$38E0,a5),d0          ; g_PlayersAlive (como o original deixava em d0)
        moveq   #0,d3
        cmpi.b  #2,d0
        bne.s   .fim
        moveq   #$7F,d1
        and.b   (MOD_SEGURA).w,d1
        beq.s   .fim
        subq.b  #1,(MOD_SEGURA).w       ; bits 0-6 > 0: não mexe no bit 7
        moveq   #1,d3                   ; passo duplo nesta passada
.fim:   rts

PassoFim:
        tst.b   (-$3A08,a5)             ; g_FrameTick: V-int durante a passada?
        beq.s   .cabe
        cmpi.b  #2,(-$38E0,a5)
        bne.s   .cena
        bset    #7,(MOD_SEGURA).w       ; estourou; a anterior também?
        beq.s   .cena
        move.b  #SEGURA_PASSO|$80,(MOD_SEGURA).w
        bra.s   .cena
.cabe:  bclr    #7,(MOD_SEGURA).w
.cena:  tst.b   (-$38C2,a5)             ; refaz o coberto: tst.b g_SceneIndexSet
        beq.s   .volta                  ; bne.s $1FA6F4
        addq.l  #4,sp
        jmp     ($1FA6F4).l
.volta: rts
        fimnovo
        elseif  PASSADAS_2P <> 30
        error   "PASSADAS_2P: 60 ou 30"
        endif

; ---------------------------------------------------------------------------
; Passo 1: corrida do VBlank (sprites quebrados com overclock)
; ---------------------------------------------------------------------------
; VDP_WaitVBlank ($1FDC5C) só espera o bit VB do status da VDP subir; não espera a V-int.
; Entre o bit subir e a V-int ser aceita, o laço principal já começa a passada seguinte
; (Spr_BeginFrame reescreve a tabela de sprites na RAM) e a V-int (VDP_FrameUpdate) manda
; por DMA essa tabela pela metade: sprites somem/piscam/trocam de pedaço. A 100% a janela
; é curta; com overclock cabem 2-5x mais instruções nela e o defeito aparece (medido:
; mesma RAM de lógica, tabela de sprites na VRAM diferente entre 200/400/500%).
; Correção: depois do bit VB subir, se o gancho da V-int é o VDP_FrameUpdate e a V-int
; não está mascarada, espera ela rodar (g_FrameUpdated, que esta rotina zera e o
; VDP_FrameUpdate liga), ou o VBlank acabar (segurança).
;
; Espera dormindo (15/12/2026): o laço que lê o status da VDP até o VBlank gasta no emulador tanto quanto código útil
; (dormir corta 29-44% do tempo de emulação a 500%). Durante a tela, a CPU dorme com STOP até uma interrupção.
; Só dorme com tudo no lugar: gancho da V-int = VDP_FrameUpdate, V-int ligada no registrador 1, máscara 0 e fora do
; VBlank. Dorme com a máscara em 7 até o STOP, que a solta: V-int pendente acorda na hora, não se perde. Acordou sem o
; trabalho da V-int (H-int, savestate): confere tudo de novo; no VBlank, cai na espera antiga.
; DORME_NOPS: com overclock o Genesis Plus GX ainda executa algumas instruções depois do STOP (a conta de ciclos do
; opcode supõe 100%). Se uma delas mascarar a V-int ("move #$2700,sr"), a CPU nunca mais acorda: foi o que travou o
; protótipo. Aqui a que vem depois abre a máscara, então nem sem os nops trava (medido a 300 e 500%); eles são margem.
DORME_NOPS      equ     16
        ifndef DORME
DORME           equ     1               ; 0 = só a espera antiga, nos mesmos endereços (teste_espera.py monta com -D DORME=0)
        endif
VBLANK_GANCHO_JOGO equ  $200+$511A      ; lea $511A(a5): VDP_FrameUpdate pela tabela de saltos

        hookjmp VDP_WaitVBlank, NovoWaitVBlank, 8
        novo
NovoWaitVBlank:
        ifndef SEM_WIDE
        jsr     EspelhoFaixas           ; wide.asm: espelho das faixas nas telas fixas (só no Wide)
        endif
        clr.b   (-$3A0C,a5)             ; g_FrameUpdated
        moveq   #$40,d0
        and.w   (-$1D48,a5),d0          ; g_VdpReg1: tela ligada?
        beq.w   .fim
.saiVB: move.w  ($C00004).l,d0          ; espera sair do VBlank (como o original)
        btst    #3,d0
        bne.s   .saiVB
        btst    #5,(-$1D47,a5)          ; g_VdpReg1 (byte baixo): V-int ligada?
        if      DORME
        beq.s   .entraVB
        else
        bra.s   .entraVB
        endif
        move.w  sr,d0
        andi.w  #$0700,d0
        bne.s   .entraVB
.dorme: cmpi.l  #VBLANK_GANCHO_JOGO,(-$3A14,a5) ; g_VBlankHook é o VDP_FrameUpdate?
        bne.s   .entraVB
        move.w  #$2700,sr
        clr.b   (-$3A0C,a5)
        move.w  ($C00004).l,d0
        btst    #3,d0
        bne.s   .acorda                 ; o VBlank começou: não dorme
        stop    #$2000
        rept    DORME_NOPS
        nop
        endm
.acorda:
        move.w  #$2000,sr
        tst.b   (-$3A0C,a5)             ; a V-int fez o trabalho do quadro?
        bne.s   .fim
        move.w  ($C00004).l,d0
        btst    #3,d0
        beq.s   .dorme                  ; outra interrupção no meio da tela: dorme de novo
.entraVB:
        move.w  ($C00004).l,d0          ; espera entrar no próximo
        btst    #3,d0
        beq.s   .entraVB
        cmpi.l  #VBLANK_GANCHO_JOGO,(-$3A14,a5) ; g_VBlankHook é o VDP_FrameUpdate?
        bne.s   .fim
        move.w  sr,d0
        andi.w  #$0700,d0
        cmpi.w  #$0500,d0               ; V-int (nível 6) mascarada: não espera
        bhi.s   .fim
.vint:  tst.b   (-$3A0C,a5)             ; a V-int já fez o trabalho do quadro?
        bne.s   .fim
        move.w  ($C00004).l,d0
        btst    #3,d0
        bne.s   .vint                   ; ainda no VBlank: continua esperando
.fim:   rts
        fimnovo

; ---------------------------------------------------------------------------
; Passo 2: ajustes fáceis
; ---------------------------------------------------------------------------
; Registro do personagem (obj+$8C, $5E bytes): +0..7 força dos ataques, +$E gravidade com
; o pulo segurado (XPlayer_Jump copia para obj+$20). Endereços no NOTAS.md.
REG_BEAST       equ     $182A16
REG_PSYLOCKE    equ     $1B9002
REG_MAGNETO     equ     $1CD99C
REG_GAMBIT      equ     $1CEE64

        remendo REG_BEAST, 8            ; original 04 04 04 04 04 08 08 08
        dc.b    4*BEAST_DANO, 4*BEAST_DANO, 4*BEAST_DANO, 4*BEAST_DANO, 4*BEAST_DANO
        dc.b    8*BEAST_DANO, 8*BEAST_DANO, 8*BEAST_DANO
        fimremendo
        remendo REG_PSYLOCKE, 8         ; original 02 00 00 00 02 00 00 00
        dc.b    PSYLOCKE_ESPADA, 0, 0, 0, PSYLOCKE_ESPADA, 0, 0, 0
        fimremendo
        remendo REG_PSYLOCKE+$E, 2
        dc.w    GRAV_PSYLOCKE
        fimremendo
        remendo REG_MAGNETO+$E, 2
        dc.w    GRAV_MAGNETO
        fimremendo
        remendo REG_GAMBIT+$E, 2
        dc.w    GRAV_GAMBIT
        fimremendo

; Wolverine_Update $197A64: move.w #$384,$C4(a4) (o $300 do limite em $197A6A não muda)
        remendo $197A64, 6
        move.w  #WOLV_REGEN,($C4,a4)
        fimremendo

; XPowerPlusPowerUp_Collect $1179AC: moveq #3,d0 (AddHealth em barras)
        remendo $1179AC, 2
        moveq   #DNA_GRANDE,d0
        fimremendo

; Tusk_Init $05CFA2: move.w #$1E,$68(a4)
        remendo $05CFA2, 6
        move.w  #TUSK_VIDA,($68,a4)
        fimremendo

; Blast_StateStick $0DCFA0: move.w #$3C,$6C(a4). O choque da caixa de controle preso na
; parede liga o bit 1 da chave; a SentinelDoor fica aberta enquanto ele está ligado.
        remendo $0DCFA0, 6
        move.w  #PORTA_ABERTA,($6C,a4)
        fimremendo

; MondoPlusPowerUp_Collect $117AD6: move.w #$900,$68(a4) -> vida cheia + vidas extras para
; quem pegou (obj+$9D: 0 = P1, 1 = P2).
        hook    $117AD6, DnaCheio, 6
        novo
DnaCheio:
        move.w  #$900,($68,a4)
        ifndef  SEM_TROCA
        jsr     (DnaRevive).l           ; passo 5: sem vidas, revive um X-Men morto do pool
        elseif  DNA_CHEIO_VIDA > 0
        lea     ($FFC958).l,a0          ; g_P1Lives (P2 em $FFC956)
        tst.b   ($9D,a4)
        beq.s   .p1
        subq.l  #2,a0
.p1:    cmpi.w  #VIDAS_MAX-DNA_CHEIO_VIDA,(a0)
        bgt.s   .teto
        addi.w  #DNA_CHEIO_VIDA,(a0)
        bra.s   .hud
.teto:  move.w  #VIDAS_MAX,(a0)
.hud:   move.b  #1,(-$38B2,a5)          ; g_HudDirty
        endif
        rts
        fimnovo

; XPlayer_UpdateCharge $1F216A (12 bytes): d0 = 2 em passo duplo, senão 1; depois soma em
; +$9E. Cyclops e Gambit multiplicam, sem passar de $20 (aqui +$9E < $20).
        hook    $1F216A, CargaPasso, 12
        novo
CargaPasso:
        moveq   #1,d0
        tst.b   (-$38DE,a5)             ; g_TwoPlayerStep
        beq.s   .simples
        moveq   #2,d0
.simples:
        moveq   #0,d1
        move.b  ($9D,a4),d1             ; 0 = P1, 1 = P2
        lea     ($FFC644).l,a0          ; g_P1Char, g_P2Char
        move.b  (a0,d1.w),d1
        cmpi.b  #1,d1                   ; Cyclops
        bne.s   .gambit
        mulu.w  #CARGA_CYCLOPS,d0
        bra.s   .teto
.gambit:
        cmpi.b  #2,d1
        bne.s   .teto
        mulu.w  #CARGA_GAMBIT,d0
.teto:  moveq   #$20,d1
        sub.w   ($9E,a4),d1             ; o que falta para encher
        cmp.w   d1,d0
        ble.s   .fim
        move.w  d1,d0
.fim:   rts                             ; ext.w d0 / add.w d0,$9E(a4) seguem no original
        fimnovo

; XPlayer_Attack $1F2080: tamanho da faísca do golpe por força (+$70). O original só reconhece
; 1, 2, 4 e 8 (o resto cai na menor); com o Beast a 16 e a Psylocke a 3 a faísca encolhia.
; Por faixa: < 2 pequena, < 4 média, < 8 grande, >= 8 a maior. Valores originais iguais.
        remendo $1F2080, 16
        subq.b  #2,d0
        blt.s   $1F2090                 ; pequena ($A4 = 8)
        subq.b  #2,d0
        blt.s   $1F209E                 ; média ($A)
        subq.b  #4,d0
        blt.s   $1F20AC                 ; grande ($C)
        bra.s   $1F20BA                 ; a maior ($E)
        fimremendo

; Clone de Magneto (chefe secreto, CloneA5, cena 43): o EVILMAGNETO já é um objeto da fase,
; na arena em x 3168, y 928, fechado atrás da parede do 3º andar. A parede é o segmento de
; colisão tipo $14 do bloco col $5B, linha 28 (x 2880-2944, y 824-936). No original só abre com
; o próprio clone morto (bit 8+tipo de g_SceneVar3B08) e o ponto (gancho de tile 6) acertado.
; Aqui o segmento é liberado ao carregar a fase: basta atravessar. O desenho da parede fica.
; CloneA5_InitTileHooks $0883B4: jsr $18F2(a5) / move.b d0,d7 (6 bytes), depois do Level_Load.
CLONE_PAREDE_LIVRE equ  1               ; 1 = parede atravessável; 0 = segredo do original

        if      CLONE_PAREDE_LIVRE
        hook    $0883B4, AbreParedeClone, 6
        novo
AbreParedeClone:
        jsr     ($18F2,a5)              ; refaz o coberto
        move.b  d0,d7
        movem.l d0-d1/a0-a1,-(sp)
        pea     (28).w                  ; linha
        pea     ($5B).w                 ; coluna
        pea     ($14).w                 ; tipo do segmento
        jsr     ($4F52,a5)              ; Seg_FindInBlock(tipo, coluna, linha)
        lea     ($C,sp),sp
        tst.l   d0
        beq.s   .fim
        move.l  d0,-(sp)
        jsr     ($4F22,a5)              ; Seg_Free
        addq.l  #4,sp
.fim:   movem.l (sp)+,d0-d1/a0-a1
        rts
        fimnovo
        endif

; ===========================================================================
; Passo 3: poderes
; ===========================================================================
; Nomes e endereços da xmen2disasm (crabsmack, MIT). Detalhes no NOTAS.md, "Poderes do passo 3".
GAMBIT_REG_ESPERA equ   REG_GAMBIT+$26  ; registro do personagem +$26: chance da espera
CLASSE_NC       equ     $113496         ; vtable do Nightcrawler (descritor no +0 do objeto)
NC_TELEPORTE    equ     $1A775E         ; Nightcrawler_StateTeleport (a viagem)
; Campos nossos no objeto do Nightcrawler: a classe tem $C6 bytes e o objeto do jogador $F0.
NC_VIGIA        equ     $E0             ; byte: NC_ARMADA = teleportou e ainda não pousou num lugar bom
NC_ARMADA       equ     $5A             ; valor mágico: o Cyclops usa o mesmo byte do objeto (raio ativo, 0/1)
NC_CONTA        equ     $E1             ; byte: quadros seguidos dentro de bloco sólido
NC_SEG          equ     $E2             ; long: +$94 (segmento seguro) de antes do teleporte
NC_SX           equ     $E6             ; word: +$98 (x seguro)
NC_SY           equ     $E8             ; word: +$9A (y seguro)
NC_SC0          equ     $EA             ; word: +$C0 (modo de escalada salvo)
NC_PX           equ     $EC             ; word: x de onde teleportou
NC_PY           equ     $EE             ; word: y de onde teleportou (último byte do objeto)

; ---------------------------------------------------------------------------
; Gambit: animação de espera. XPlayer_StateStand sorteia 0-$FFF quando a animação de parado
; acaba; acima de registro+$26 toca a espera (+$44, $1CEC6E). O Gambit tinha $1B58: nunca.
        remendo GAMBIT_REG_ESPERA, 2
        dc.w    GAMBIT_ESPERA
        fimremendo

; ---------------------------------------------------------------------------
; Gambit: cartas até a borda da vista. Gambit_UpdateCard já só solta a carta 50 px fora da vista
; (ou ao acertar inimigo/parede); aqui a vista vira a larga (-M..320+M, passo 4).
        remendo $1CF490, 6              ; add.l #$140,d0 (borda direita; passo 4: 320 + M)
        add.l   (WSV_DIRL).w,d0
        nop
        fimremendo
        hookjmp $1CF4EE, CartaEsq, 8    ; cmp.w g_CameraX,d5 / blt $1CF63A (desenha?)
        novo
CartaEsq:
        move.w  (-$348E,a5),d0
        add.w   (WS_NEGM).w,d0          ; borda esquerda da vista: câmera - M
        cmp.w   d0,d5
        blt.s   .fora
        jmp     ($1CF4F6).l
.fora:  jmp     ($1CF63A).l
        fimnovo
        remendo $1CF642, 4              ; moveq #$32,d1 / sub.l d1,d0 (camX - 50: solta a carta)
        sub.l   (WS_CARTA).w,d0         ; camX - 50 - M
        fimremendo

; ---------------------------------------------------------------------------
; Cyclops: o raio cruza a tela. O raio são peças de sprite de um registro por direção/nível
; (Cyclops_StartBeam); Cyclops_DrawBeam sonda o mapa até o comprimento do registro (byte, 216 px
; na horizontal) e corta o desenho e o acerto na parede. Registros novos (raio_cyclops.inc, gerado
; da ROM por gerar_raio.py) repetem a peça do meio até RAIO_ALCANCE; a sonda nova para na parede
; ou na borda da vista. Os ponteiros dos registros ficam na tabela de saltos ($200 + jt + 2).
        remendo $200+$4A4A+2, 4
        dc.l    Raio_4A4A
        fimremendo
        remendo $200+$4A52+2, 4
        dc.l    Raio_4A52
        fimremendo
        remendo $200+$4A5A+2, 4
        dc.l    Raio_4A5A
        fimremendo
        remendo $200+$4A62+2, 4
        dc.l    Raio_4A62
        fimremendo
        remendo $200+$4A6A+2, 4
        dc.l    Raio_4A6A
        fimremendo
        remendo $200+$4A72+2, 4
        dc.l    Raio_4A72
        fimremendo
        remendo $200+$4A7A+2, 4
        dc.l    Raio_4A7A
        fimremendo
        remendo $200+$4A82+2, 4
        dc.l    Raio_4A82
        fimremendo
        remendo $200+$4A8A+2, 4
        dc.l    Raio_4A8A
        fimremendo
        remendo $200+$4A92+2, 4
        dc.l    Raio_4A92
        fimremendo
        remendo $200+$4A9A+2, 4         ; reto em pé (Cyclops_StateGroundAim)
        dc.l    Raio_4A9A
        fimremendo
        novo
        include "raio_cyclops.inc"
        fimnovo

; Cyclops_DrawBeam $1E16EA: d0/d1 = passo x/y da sonda (já espelhado), d2 = distância por passo,
; a2 = instância do sprite, a3 = jogador, a4 = registro do nível. A sonda original (até $1E1770)
; testa Tile_TestAt a cada passo até o byte +$D; achou parede liga +$90 bit 5 e corta pela
; direção (Tbl_BeamCutCases). Aqui: comprimento da word +$E quando +$D = $FF, e para também ao
; sair da vista (sem ligar o bit 5). Termina como o original em $1E1772 (d7/d6 = corte x/y, -1 = sem).
        hookjmp $1E16EA, SondaRaio, 8
        novo
SondaRaio:
        move.w  d0,(-$12,a6)
        move.w  d1,(-$14,a6)
        move.w  d2,-(sp)                ; distância por passo
        move.w  (-$6,a6),d7             ; origem na tela -> mundo
        move.w  (-$8,a6),d6
        add.w   (-$348E,a5),d7          ; g_CameraX
        add.w   (-$3490,a5),d6          ; g_CameraY
        moveq   #0,d3
        move.b  (-$35CA,a5),d3          ; g_SolidMapIsBg
        seq     d3
        moveq   #0,d4
        moveq   #0,d5
        move.b  ($D,a4),d5
        cmpi.b  #$FF,d5
        bne.s   .laco
        move.w  ($E,a4),d5
.laco:  move.w  d7,d0                   ; fora da vista? corta sem marcar parede
        sub.w   (-$348E,a5),d0
        cmp.w   (WS_NEGM).w,d0          ; vista: -M .. 320 + M (passo 4)
        blt.s   .vista
        cmp.w   (WSV_DIR).w,d0
        bge.s   .vista
        move.w  d6,d0
        sub.w   (-$3490,a5),d0
        blt.s   .vista
        cmpi.w  #VISTA_ALT,d0
        bge.s   .vista
        pea     (1).w
        pea     ($7800).w
        move.l  d3,-(sp)
        move.w  d6,d0
        ext.l   d0
        move.l  d0,-(sp)
        move.w  d7,d0
        ext.l   d0
        move.l  d0,-(sp)
        move.l  a3,-(sp)
        jsr     ($3FC2,a5)              ; Tile_TestAt
        lea     ($18,sp),sp
        tst.b   d0
        bne.s   .parede
        add.w   (-$12,a6),d7
        add.w   (-$14,a6),d6
        add.w   (sp),d4
        cmp.w   d4,d5
        bge.s   .laco
        moveq   #-1,d7                  ; chegou ao fim sem corte
        moveq   #-1,d6
        bra.s   .fim
.parede:
        moveq   #$20,d0
        or.l    d0,($90,a3)
.vista: moveq   #0,d0                   ; corte pela direção (Tbl_BeamCutCases)
        move.b  ($C,a4),d0
        moveq   #-1,d6
        move.w  d4,d7                   ; 0 reta: só x
        tst.b   d0
        beq.s   .fim
        moveq   #-1,d7
        move.w  d4,d6                   ; 1/2 vertical: só y
        cmpi.b  #3,d0
        blt.s   .fim
        move.w  d4,d7                   ; 3/4 diagonal: os dois
.fim:   addq.l  #2,sp
        jmp     ($1E1772).l
        fimnovo

; Cyclops_DrawBeam_Emit: só desenha peças dentro da vista (o resto conta para o acerto até o corte).
        remendo $1E182A, 4              ; cmpi.w #-$20,d7 (passo 4: -32 - M)
        cmp.w   (WSV_ESQ20).w,d7
        fimremendo
        remendo $1E1830, 4              ; cmpi.w #$140,d7 (320 + M)
        cmp.w   (WSV_DIR).w,d7
        fimremendo
        remendo $1E1848, 6              ; cmpi.w #$50,d0 / beq.s $1E188C (tabela cheia)
        cmpi.w  #RAIO_SPR_MAX,d0
        bge.s   $1E188C
        fimremendo

; ---------------------------------------------------------------------------
; Magneto voa num segundo pulo que se segura (v0.15, pedido em teste; até a v0.14 era A): C apertado no ar
; começa a voar, na hora, e enquanto C está seguro ele voa para onde o direcional aponta (8 direções); soltou,
; cai. Sem direção, o flutuar do original (Magneto_HoverDamp: freia e balança). O C do pulo, por mais que fique
; preso, é só o pulo; sair da beirada ou descer pelo piso fino com C preso desde o chão também não voa. O tiro no ar (B) é outro estado, intocado: ele volta a flutuar depois.
; Colisão com parede/teto é a do jogo (o voo só muda velocidade/aceleração); limites da fase pelos da câmera.
CLASSE_MAG      equ     $11379A         ; classe (tabela de métodos) do Magneto jogador; só ele a usa
MAG_ARMADO      equ     $E0             ; objeto do Magneto, b: 1 = o C seguro foi apertado no ar: vale como voo
MAG_HOVER       equ     $200+$467A+2    ; long: animação de flutuar (Tbl_MagnetoAnim)
BOMBA_SEGURA    equ     $FE             ; FluxBomb, b: held
PAD_A           equ     $40
PAD_B           equ     $10
PAD_C           equ     $20

; saiu do chão (slot +$8E): o C do chão ainda não vale como voo
        remendo CLASSE_MAG+$8E, 4
        dc.l    MagSaiuDoChao
        fimremendo
; Magneto_AirSteer $1CDB3E (depois do link/movem/movea; a4 = jogador): tst.b $9D(a4) / seq d3.
        hookjmp $1CDB3E, MagnetoAr, 6
        novo
MagSaiuDoChao:
        movea.l (4,sp),a0
        clr.b   (MAG_ARMADO,a0)
        jmp     ($1F0188).l             ; XPlayer_LeaveGround

; a4 = jogador: d1 = botões seguros, a1 = endereço do latch
MagPad:
        move.w  (-$3A36,a5),d1          ; g_Pad1Held
        lea     (-$3A2E,a5),a1          ; g_Pad1Latch
        tst.b   ($9D,a4)
        beq.s   .fim
        move.w  (-$3A38,a5),d1          ; g_Pad2Held
        lea     (-$3A30,a5),a1          ; g_Pad2Latch
.fim:   rts

; a4 = jogador, d0 = animação
MagAnim:
        move.l  d0,-(sp)
        move.l  a4,-(sp)
        jsr     ($4E42,a5)              ; Obj_SetAnim
        addq.l  #8,sp
        rts

MagnetoAr:
        bsr.s   MagPad
        btst    #5,d1                   ; C seguro?
        bne.s   .seguro
        clr.b   (MAG_ARMADO,a4)
        bra.s   .cai                    ; o caminho original limpa +$44 e cai
.seguro:
        move.l  (MAG_HOVER).l,d0
        cmp.l   ($44,a4),d0
        beq.s   .consome                ; já voando
        moveq   #PAD_C,d0
        and.w   (a1),d0
        bne.s   .comeca                 ; C apertado no ar
        tst.b   (MAG_ARMADO,a4)         ; ainda o mesmo aperto, depois de uma esquiva ou de um golpe: volta a voar
        beq.s   .cai
.comeca:
        st      (MAG_ARMADO,a4)
        move.l  (MAG_HOVER).l,d0
        bsr.s   MagAnim
.consome:
        bsr.s   MagPad
        andi.w  #$FFFF-PAD_C,(a1)
        bsr.w   Voar
        jmp     ($1CDCDE).l             ; epílogo do Magneto_AirSteer
.cai:   jmp     ($1CDBC0).l
        fimnovo

; ---------------------------------------------------------------------------
; A bola do Magneto (A, bomba de fluxo): vai reto enquanto A está seguro, até a borda da vista (o original
; parava em 45 quadros, 90 px), e estoura ao soltar ou ao chegar lá. Agora também no ar, voando ou não: dois
; estados novos no lugar dos três especiais no ar (+$C6/+$CA/+$CE, que no original só chamavam o AirSteer), com as
; animações do tiro no ar; o voo continua durante o gesto. Depois do gesto ele fica solto com a bola ainda
; segura: quem confere o A é a própria bola.
        remendo CLASSE_MAG+$C6, 12
        dc.l    MagBolaAr, MagBolaAr, MagBolaAr
        fimremendo
; FluxBomb_StateHeld $15903A (a4 = bomba): tst.b held / beq / tst.w countdown / ble. Só a do jogador; a do
; EVILMAGNETO é o FluxBomb_StateThrown.
        hookjmp $15903A, BolaSegura, 12
; Magneto_SpawnFluxBomb $15990A (move.l #$200,d6): velocidade da bola do jogador
        remendo $15990C, 4
        dc.l    BOLA_VEL
        fimremendo
        novo
BolaSegura:
        tst.b   (BOMBA_SEGURA,a4)
        beq.s   .estoura
        lea     ($FFEAA8).w,a0          ; P1
        move.w  (-$3A36,a5),d1
        bsr.s   .dono
        beq.s   .voa
        lea     ($FFE9B8).w,a0          ; P2
        move.w  (-$3A38,a5),d1
        bsr.s   .dono
        bne.s   .estoura                ; soltou o A (ou o dono saiu de campo)
.voa:                                   ; dentro da vista? Só no eixo em que ela anda: voando no alto da tela
        move.l  ($92,a4),d1             ; a mão fica fora da vista, e a bola reta tem de cruzar assim mesmo
        lsr.l   #8,d1                   ; ângulo em graus
        cmpi.w  #90,d1
        beq.s   .vertical
        cmpi.w  #270,d1
        beq.s   .vertical
        move.l  ($8,a4),d0
        asr.l   #8,d0
        sub.w   (-$348E,a5),d0          ; g_CameraX
        move.w  (WS_NEGM).w,d1
        addi.w  #BOLA_BORDA,d1
        cmp.w   d1,d0
        blt.s   .estoura
        move.w  (WSV_DIR).w,d1
        subi.w  #BOLA_BORDA,d1
        cmp.w   d1,d0
        bge.s   .estoura
        tst.b   ($94,a4)                ; 0 e 180 graus: só o eixo x
        beq.s   .continua
        cmpi.b  #180,($94,a4)
        beq.s   .continua
.vertical:
        move.l  ($C,a4),d0
        asr.l   #8,d0
        sub.w   (-$3490,a5),d0          ; g_CameraY
        cmpi.w  #BOLA_BORDA,d0
        blt.s   .estoura
        cmpi.w  #VISTA_ALT-BOLA_BORDA,d0
        bge.s   .estoura
.continua:
        jmp     ($159046).l
.estoura:
        jmp     ($15905A).l
; Z = 1 se o jogador a0 (botões d1) é o Magneto desta bola e segura o A
.dono:  cmpi.l  #CLASSE_MAG,(a0)
        bne.s   .nao
        move.w  ($C0,a0),d0             ; +$BE long: a bomba dele (parte baixa do endereço)
        cmp.w   a4,d0
        bne.s   .nao
        not.w   d1
        btst    #6,d1
.nao:   rts

; StateControl despacha para cá com A no latch, no ar. Estado: (4,sp) = jogador.
MagBolaAr:
        movem.l d3/a4,-(sp)
        movea.l ($C,sp),a4
        bsr.w   MagPad
        andi.w  #$FFFF-PAD_A,(a1)       ; consome o A
        moveq   #7,d3                   ; mira: como os ataques no ar (Magneto_AirAttack*): 7 reto, 6 diagonal
        btst    #0,d1                   ; para cima, 5 cima, 8 diagonal para baixo, 9 baixo; à esquerda é 9 - d3
        beq.s   .baixo
        moveq   #5,d3
        btst    #3,d1
        bne.s   .cimadir
        btst    #2,d1
        beq.s   .lado
        ori.b   #$10,($2E,a4)
        moveq   #6,d3
        bra.s   .lado
.cimadir:
        andi.b  #$EF,($2E,a4)
        moveq   #6,d3
        bra.s   .lado
.baixo: btst    #1,d1
        beq.s   .lado
        moveq   #9,d3
        btst    #3,d1
        bne.s   .baixodir
        btst    #2,d1
        beq.s   .lado
        ori.b   #$10,($2E,a4)
        moveq   #8,d3
        bra.s   .lado
.baixodir:
        andi.b  #$EF,($2E,a4)
        moveq   #8,d3
.lado:  btst    #4,($2E,a4)
        beq.s   .mira
        neg.w   d3
        addi.w  #9,d3
.mira:  move.w  d3,($BC,a4)             ; aimDir
        clr.w   ($12,a4)                ; +$12: 1 = voando (como o tiro no ar)
        move.l  (MAG_HOVER).l,d0
        cmp.l   ($44,a4),d0
        bne.s   .gesto
        move.w  #1,($12,a4)
.gesto: ext.l   d3
        move.l  d3,-(sp)
        jsr     ($3E2A,a5)              ; Magneto_AirShotAnim(mira)
        addq.l  #4,sp
        bsr.w   MagAnim
        lea     EstBolaLanca(pc),a0
        bsr.w   MagEstado
        ifndef SEM_MOVIMENTO
        moveq   #0,d0                   ; conta como ataque em andamento, como o B: a esquiva (Y) pode cortar o gesto
        move.b  ($9D,a4),d0
        lsl.w   #4,d0
        lea     (MV_BASE).w,a0
        adda.w  d0,a0
        move.b  #1,(MV_ATQ,a0)
        clr.b   (MV_ATQT,a0)
        endif
        bsr.w   MagVoo
        bra.s   MagSai

; gesto até a bola sair
EstBolaLanca:
        movem.l d3/a4,-(sp)
        movea.l ($C,sp),a4
        btst    #4,($4,a4)
        bne.s   .ar
        bsr.w   MagPad                  ; pousou antes de lançar: o A seguro vira a bola do chão
        andi.w  #PAD_A,d1
        or.w    d1,(a1)
        bra.s   MagPousou
.ar:    bsr.w   MagVoo
        tst.l   ($44,a4)
        bne.s   MagSai
        bsr.w   BolaCria
        moveq   #0,d0
        move.w  ($BC,a4),d0
        move.l  d0,-(sp)
        jsr     ($3E32,a5)              ; Magneto_AirShotEndAnim(mira)
        addq.l  #4,sp
        bsr.w   MagAnim
        lea     EstBolaFim(pc),a0
        bsr.s   MagEstado
        bra.s   MagSai

; fim do gesto, e volta ao voo (ou à queda)
EstBolaFim:
        movem.l d3/a4,-(sp)
        movea.l ($C,sp),a4
        btst    #4,($4,a4)
        beq.s   MagPousou
        bsr.s   MagVoo
        tst.l   ($44,a4)
        bne.s   MagSai
        tst.w   ($12,a4)
        beq.s   .controle
        move.l  (MAG_HOVER).l,d0
        bsr.w   MagAnim
.controle:
        bsr.s   MagControle
MagSai: moveq   #8,d0
        and.w   ($4,a4),d0
        movem.l (sp)+,d3/a4
        rts

; pousou no meio do gesto: direção segura volta ao latch e o controle roda já (como o tiro no ar)
MagPousou:
        bsr.w   MagPad
        andi.w  #$C,d1
        or.w    d1,(a1)
        bsr.s   MagControle
        move.l  a4,-(sp)
        movea.l ($5C,a4),a0
        jsr     (a0)
        addq.l  #4,sp
        movem.l (sp)+,d3/a4
        rts

MagControle:
        movea.l (a4),a0
        movea.l ($A6,a0),a0             ; XPlayer_StateControl
MagEstado:
        clr.w   ($6C,a4)
        move.l  a0,($5C,a4)
        rts

; um quadro do voo (ou da queda) durante o gesto; não vira: a animação e a mira são do lado em que começou
MagVoo:
        bsr.w   MagPad
        btst    #5,d1                   ; C seguro?
        beq.s   .solta
        tst.w   ($12,a4)
        bne.s   .voa
        moveq   #PAD_C,d0               ; começa a voar no meio do gesto, com a regra do MagnetoAr
        and.w   (a1),d0
        bne.s   .comeca
        tst.b   (MAG_ARMADO,a4)
        beq.s   .cai
.comeca:
        st      (MAG_ARMADO,a4)
        move.w  #1,($12,a4)
.voa:   andi.w  #$FFFF-PAD_C,(a1)
        move.b  ($2E,a4),-(sp)
        bsr.w   Voar
        move.b  (sp)+,d0
        andi.b  #$10,d0
        andi.b  #$EF,($2E,a4)
        or.b    d0,($2E,a4)
        rts
.solta: clr.w   ($12,a4)
        clr.b   (MAG_ARMADO,a4)
.cai:   movea.l ($8C,a4),a0             ; registro: gravidade normal
        move.w  ($E,a0),($20,a4)
        clr.w   ($1E,a4)
        rts

; a4 = jogador: cria a bola na mão, segura
BolaCria:
        movem.l d2-d3,-(sp)
        move.w  ($BC,a4),d3
        moveq   #0,d0
        cmpi.w  #$701,($68,a4)          ; forte com mais de 7 barras, como no chão
        blt.s   .fraca
        moveq   #1,d0
.fraca: move.l  d0,-(sp)
        clr.l   -(sp)                   ; de pé
        pea     (1).w                   ; do jogador
        move.w  d3,d0                   ; 0 e 9 (reto para baixo) não existem no Magneto_BombOrigin
        bne.s   .n0
        moveq   #1,d0
.n0:    cmpi.w  #9,d0
        bne.s   .n9
        moveq   #8,d0
.n9:    ext.l   d0
        move.l  d0,-(sp)
        move.l  ($C,a4),-(sp)
        move.l  ($8,a4),-(sp)
        jsr     ($3E52,a5)              ; Magneto_SpawnFluxBomb
        lea     ($18,sp),sp
        move.l  d0,($BE,a4)
        beq.s   .fim
        movea.l d0,a0
        move.b  #1,(BOMBA_SEGURA,a0)
        tst.w   d3
        beq.s   .baixo
        cmpi.w  #9,d3
        bne.s   .fim
.baixo: move.l  #$1400,d0               ; a mão do tiro reto para baixo (Magneto_ShotOriginAir): 20, -18
        tst.w   d3
        bne.s   .dir
        neg.l   d0
.dir:   add.l   ($8,a4),d0
        move.l  d0,($8,a0)
        move.l  ($C,a4),d0
        addi.l  #$1200,d0
        move.l  d0,($C,a0)
        move.l  #270<<8,($92,a0)        ; ângulo
.fim:   movem.l (sp)+,d2-d3
        rts
        fimnovo

; FluxBomb_HitTilesInArea $158658: coluna do fim da vista (câmera + 11 blocos). No Wide a explosão também
; quebra os blocos das margens.
        hook    $158658, BolaColunas, 8 ; moveq #$B,d1 / add.l d1,d0 / move.w d0,(-$10,a6)
        novo
BolaColunas:                            ; d5 = d0 = coluna da câmera
        moveq   #$B,d1
        add.l   d1,d0
        tst.w   (WS_M).w
        beq.s   .fim
        move.w  (-$348E,a5),d5
        add.w   (WS_NEGM).w,d5
        bpl.s   .esq
        moveq   #0,d5
.esq:   asr.w   #5,d5
        ext.l   d5
        move.w  (-$348E,a5),d0
        add.w   (WSV_DIR).w,d0
        subq.w  #1,d0
        asr.w   #5,d0
.fim:   move.w  d0,(-$10,a6)
        rts
        fimnovo

        novo
; Voar: a4 = jogador, d1 = botões seguros. Direção -> aceleração em +$1E/+$20 até a velocidade
; VOO_VEL (VOO_DIAG na diagonal); sem direção, Magneto_HoverDamp(jogador, 1, 1) como o original.
Voar:
        moveq   #0,d2                   ; dx
        moveq   #0,d3                   ; dy
        move.w  (-$3B9A,a5),d0          ; g_PadMaskRight
        and.w   d1,d0
        beq.s   .esq
        moveq   #1,d2
        andi.b  #$EF,($2E,a4)           ; olha para a direita
.esq:   move.w  (-$3B98,a5),d0          ; g_PadMaskLeft
        and.w   d1,d0
        beq.s   .cima
        moveq   #-1,d2
        ori.b   #$10,($2E,a4)           ; olha para a esquerda
.cima:  move.w  (-$3B9E,a5),d0          ; g_PadMaskUp
        and.w   d1,d0
        beq.s   .baixo
        moveq   #-1,d3
.baixo: move.w  (-$3BA0,a5),d0          ; g_PadMaskDown
        and.w   d1,d0
        beq.s   .limites
        moveq   #1,d3
.limites:                               ; não passa do topo, do fundo nem das laterais da fase
        move.l  ($8,a4),d0
        asr.l   #8,d0
        move.w  (-$3A90,a5),d1          ; g_CamMinX
        addi.w  #VOO_BORDA,d1
        cmp.w   d1,d0
        bgt.s   .lmax
        tst.w   d2
        bpl.s   .lmax
        moveq   #0,d2
.lmax:  move.w  (-$3A8E,a5),d1          ; g_CamMaxX
        addi.w  #320-VOO_BORDA,d1
        cmp.w   d1,d0
        blt.s   .ltopo
        tst.w   d2
        ble.s   .ltopo
        moveq   #0,d2
.ltopo: move.l  ($C,a4),d0
        asr.l   #8,d0
        move.w  (-$3A94,a5),d1          ; g_CamMinY
        addi.w  #VOO_TETO,d1
        cmp.w   d1,d0
        bgt.s   .lfundo
        tst.w   d3
        bpl.s   .lfundo
        moveq   #0,d3
.lfundo:
        move.w  (-$3A92,a5),d1          ; g_CamMaxY
        addi.w  #VISTA_ALT-8,d1
        cmp.w   d1,d0
        blt.s   .vel
        tst.w   d3
        ble.s   .vel
        moveq   #0,d3
.vel:   move.w  d2,d0
        or.w    d3,d0
        bne.s   .dir
        pea     (1).w                   ; parado: o flutuar do original
        pea     (1).w
        move.l  a4,-(sp)
        jsr     ($1CDA48).l             ; Magneto_HoverDamp
        lea     ($C,sp),sp
        rts
.dir:   move.w  #VOO_VEL,d1
        tst.w   d2
        beq.s   .reta
        tst.w   d3
        beq.s   .reta
        move.w  #VOO_DIAG,d1
.reta:  muls.w  d1,d2                   ; alvo vx
        muls.w  d1,d3                   ; alvo vy
        sub.w   ($16,a4),d2             ; falta em x
        bsr.s   .limita
        move.w  d2,($1E,a4)
        move.w  d3,d2
        sub.w   ($18,a4),d2             ; falta em y
        bsr.s   .limita
        move.w  d2,($20,a4)
        rts
.limita:
        cmpi.w  #VOO_ACEL,d2
        ble.s   .lneg
        move.w  #VOO_ACEL,d2
        rts
.lneg:  cmpi.w  #-VOO_ACEL,d2
        bge.s   .lok
        move.w  #-VOO_ACEL,d2
.lok:   rts
        fimnovo

; ---------------------------------------------------------------------------
; Nightcrawler: o teleporte atravessa paredes e pisos. Obj_CollideSegs $1F8BAC (lea $C(a7),a7 /
; cmpi.w #2,d0, depois do Seg_CollideObj): durante a viagem (estado Nightcrawler_StateTeleport) o
; contato vira "nenhum" (1). Mesmo lugar do Wall Warp do BillyTime!, que olhava só o P1 por flags.
        hookjmp $1F8BAC, AtravessaNC, 8
        novo
AtravessaNC:
        lea     ($C,a7),a7
        cmpi.l  #CLASSE_NC,(a4)
        bne.s   .normal
        cmpi.l  #NC_TELEPORTE,($5C,a4)
        bne.s   .normal
        moveq   #1,d0
.normal:
        cmpi.w  #2,d0
        jmp     ($1F8BB4).l
        fimnovo

; Nightcrawler_TeleportVanish $1A76F0 (começo da viagem; a4 = jogador): guarda o chão seguro de
; antes (+$94/+$98/+$9A/+$C0, que XClimber_SaveSafePos grava parado no chão) e liga a vigia.
        hookjmp $1A76F0, ArmaNC, 8
        novo
ArmaNC:
        move.l  ($94,a4),(NC_SEG,a4)
        move.w  ($98,a4),(NC_SX,a4)
        move.w  ($9A,a4),(NC_SY,a4)
        move.w  ($C0,a4),(NC_SC0,a4)
        move.l  ($8,a4),d0
        asr.l   #8,d0
        move.w  d0,(NC_PX,a4)
        move.l  ($C,a4),d0
        asr.l   #8,d0
        move.w  d0,(NC_PY,a4)
        move.b  #NC_ARMADA,(NC_VIGIA,a4)
        clr.b   (NC_CONTA,a4)
        move.l  (-$35B6,a5),-(a7)       ; refaz: move.l g_Camera,-(a7) / jsr Cam_ClampLookToPlayers
        jsr     ($3EA2,a5)
        jmp     ($1A76F8).l
        fimnovo

; Nightcrawler_UpdateCharge $1A7A86 (slot +$76, todo quadro no fim do XPlayer_Update, depois do
; movimento e da colisão): com a vigia ligada e fora da viagem, se o meio do corpo está em bloco
; sólido (ou fora do mapa) por NC_PRESO quadros seguidos, ou caiu abaixo do fundo da fase, volta
; ao chão seguro guardado (XClimber_PlaceAtSafePos, como o reaparecer do 2P: sem dano).
; Também volta quem ficou num bolsão fechado do mapa (bolsoes.inc: ninguém entra ali no original, e
; quem trocasse ou morresse ali prendia a equipe) e quem passou NC_FORA quadros fora da vista: a
; câmera não chega nele (arena travada do chefe, câmera de roteiro, fora do mapa).
; Enquanto armada, o ponto seguro (+$94..) fica o de antes: é nele que o parceiro ou o próximo
; X-Men reaparece. Pousou (ou agarrou) num lugar bom e à vista: desliga a vigia.
        hookjmp $1A7A86, VigiaNC, 8
        novo
VigiaNC:
        move.l  (4,sp),a0
        cmpi.b  #NC_ARMADA,(NC_VIGIA,a0)
        bne.w   .volta
        cmpi.l  #NC_TELEPORTE,($5C,a0)
        beq.w   .volta
        movem.l d2-d3/a2,-(sp)
        movea.l a0,a2
        move.l  (NC_SEG,a2),($94,a2)
        move.l  (NC_SX,a2),($98,a2)
        tst.w   ($68,a2)                ; morrendo: deixa morrer (reaparece no ponto seguro)
        ble.w   .fim
        move.l  ($C,a2),d3
        asr.l   #8,d3                   ; y do pé
        move.w  (-$3A92,a5),d0          ; g_CamMaxY: fundo da fase = isto + 224
        addi.w  #VISTA_ALT+NC_FUNDO,d0
        cmp.w   d0,d3
        bgt.w   .resgata
        pea     (0).w                   ; não roda gancho de bloco
        pea     ($4000).w               ; só o bit de sólido
        moveq   #0,d0
        tst.b   (-$35CA,a5)             ; g_SolidMapIsBg
        seq     d0
        neg.b   d0
        move.l  d0,-(sp)
        subi.w  #NC_MEIO,d3
        ext.l   d3
        move.l  d3,-(sp)
        move.l  ($8,a2),d0
        asr.l   #8,d0
        move.l  d0,-(sp)
        clr.l   -(sp)
        jsr     ($3FC2,a5)              ; Tile_TestAt: 1 = sólido ou fora do mapa
        lea     ($18,sp),sp
        tst.b   d0
        bne.s   .preso
        bsr.w   EmBolsao
        beq.s   .livre
.preso: addq.b  #1,(NC_CONTA,a2)
        cmpi.b  #NC_PRESO,(NC_CONTA,a2)
        bhs.w   .resgata
        bra.w   .fim
.livre: bsr     ForaDaVista
        beq.s   .avista
        addq.b  #1,(NC_CONTA,a2)
        cmpi.b  #NC_FORA,(NC_CONTA,a2)
        bhs.w   .resgata
        bra     .fim
.avista:
        clr.b   (NC_CONTA,a2)
        move.w  #$1000,d0               ; +4 $1000 = no ar
        and.w   ($4,a2),d0
        bne.w   .fim
        clr.b   (NC_VIGIA,a2)           ; pousou num lugar bom
        bra.w   .fim
.resgata:
        clr.b   (NC_VIGIA,a2)
        clr.b   (NC_CONTA,a2)
        move.l  a2,-(sp)                ; solta do chão em que está: senão o SaveSafePos do próximo
        jsr     ($4E7A,a5)              ; quadro, que roda antes do PlaceAtSafePos, gravava esse
        addq.l  #4,sp                   ; chão como ponto seguro e ele voltava para o lugar ruim
        clr.w   ($6C,a2)
        move.l  (NC_SEG,a2),($94,a2)
        move.w  (NC_SX,a2),($98,a2)
        move.w  (NC_SY,a2),($9A,a2)
        move.w  (NC_SC0,a2),($C0,a2)
        andi.w  #$FFFC,($C0,a2)         ; idem para parede/teto agarrado (bits 0-1)
        tst.l   ($94,a2)
        beq.s   .dondesaiu              ; ainda não pisou em chão nenhum nesta cena
        move.w  ($98,a2),d0
        move.w  ($9A,a2),d1
        bsr     NoAlcance               ; a câmera não vai mais lá (mudou de sala no ar): volta para
        bne.s   .seguro                 ; onde teleportou
        move.w  (NC_PX,a2),d0
        move.w  (NC_PY,a2),d1
        bsr     NoAlcance
        beq.s   .seguro
.dondesaiu:
        sf      d3
        move.w  (NC_PX,a2),d0
        move.w  (NC_PY,a2),d1
        bra.s   .poe
.seguro:
        st      d3
        move.w  ($98,a2),d0
        move.w  ($9A,a2),d1
.poe:   ext.l   d0
        lsl.l   #8,d0
        move.l  d0,($8,a2)
        ext.l   d1
        lsl.l   #8,d1
        move.l  d1,($C,a2)
        clr.l   ($16,a2)                ; vx, vy
        clr.l   ($1E,a2)                ; ax, ay
        andi.l  #$FF5FFFBF,($90,a2)     ; sem $800000/$200000 (teleporte) e $40
        clr.w   ($10,a2)
        movea.l (-$35B6,a5),a0          ; câmera: tira o desvio do teleporte
        andi.w  #$FFEF,($4A,a0)
        move.b  #1,(-$3892,a5) ; g_CamModeSwitched: a câmera absorve o salto
        movea.l (a2),a0
        tst.b   d3
        bne.s   .chao
        move.l  ($A6,a0),($5C,a2)       ; no ar: estado de controle, e cai
        bra.s   .fim
.chao:  move.l  a2,-(sp)
        movea.l ($9E,a0),a1             ; PlaceAtSafePos (XClimber: re-agarra parede/teto)
        jsr     (a1)
        addq.l  #4,sp
.fim:   movem.l (sp)+,d2-d3/a2
.volta: link    a6,#0                   ; refaz o coberto
        movem.l d3/a4,-(a7)
        jmp     ($1A7A8E).l

; Z = 0 se o bloco do meio do corpo (a2 = jogador, d3 = y do meio) está num bolsão da cena.
EmBolsao:
        movem.l d1-d2/a0,-(sp)
        move.l  ($8,a2),d1
        asr.l   #8,d1
        asr.w   #5,d1                   ; bloco x
        move.w  d3,d2
        asr.w   #5,d2                   ; bloco y
        lea     BolsoesNC(pc),a0
.cena:  move.w  (a0)+,d0
        bmi.s   .nao
        cmp.w   ($FFCC64).w,d0
        bne.s   .pula
        cmp.w   (a0),d1
        blt.s   .pula
        cmp.w   (2,a0),d2
        blt.s   .pula
        cmp.w   (4,a0),d1
        bgt.s   .pula
        cmp.w   (6,a0),d2
        bgt.s   .pula
        moveq   #1,d0
        bra.s   .sai
.pula:  addq.l  #8,a0
        bra.s   .cena
.nao:   moveq   #0,d0
.sai:   movem.l (sp)+,d1-d2/a0          ; não mexe nos flags
        tst.b   d0
        rts

; Z = 0 se o jogador a2 (d3 = y do meio) está fora do que a câmera mostra, com folga.
ForaDaVista:
        move.l  ($8,a2),d0
        asr.l   #8,d0
        sub.w   ($FFCD72).w,d0          ; g_CameraX
        add.w   (WS_M).w,d0
        addq.w  #8,d0
        bmi.s   .fora
        sub.w   (WS_M).w,d0
        sub.w   (WS_M).w,d0
        cmpi.w  #320+16,d0
        bgt.s   .fora
        move.w  d3,d0
        sub.w   ($FFCD70).w,d0          ; g_CameraY
        bmi.s   .fora                   ; em cima do teto da sala
        cmpi.w  #VISTA_ALT+NC_FOLGAY,d0
        bgt.s   .fora
        moveq   #0,d0
        rts
.fora:  moveq   #1,d0
        rts

        include "bolsoes.inc"
        fimnovo

; ---------------------------------------------------------------------------
; Passo 4: vista larga + câmera (patch/wide.asm)
        ifndef SEM_WIDE
        include "wide.asm"
        elseif
; sem o passo 4 (só para experimento: raio e cartas ficam errados)
WS_M            equ     $FFFF00
WS_NEGM         equ     $FFFF02
WSV_DIR         equ     $FFFF42
WSV_DIRL        equ     $FFFF48
WS_CARTA        equ     $FFFF1C
WSV_ESQ20       equ     $FFFF40
        endif

; ---------------------------------------------------------------------------
; Passo 5: troca dinâmica de personagem (patch/troca.asm)
        ifndef SEM_TROCA
        include "troca.asm"
        include "portoes.asm"
; Passo 6: save em SRAM e semente do sorteio (patch/save.asm; usa o troca.asm)
        ifndef SEM_SAVE
        include "save.asm"
        endif
        endif

; ---------------------------------------------------------------------------
; Passo 7: movimento estilo Dead Cells (patch/movimento.asm)
        ifndef SEM_MOVIMENTO
        include "movimento.asm"
        endif

; ---------------------------------------------------------------------------
; Passo 8: tela de título "CLONE WARS PLUS" e crédito do mod (patch/titulo.asm)
        ifndef SEM_TITULO
        include "titulo.asm"
        endif

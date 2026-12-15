; ---------------------------------------------------------------------------
; Portões: arenas de chefe que fecham e trancam a câmera quando "todo jogador vivo" já passou.
; ---------------------------------------------------------------------------
; Incluído pelo main.asm depois do troca.asm (usa ModLigado, EmJogo e ObjJogador). Tabela no NOTAS.md.
; No original morto conta como "passou", e não faz mal: a morte do último recarrega a fase. Com a troca
; ele volta na mesma fase, no último chão seguro, e ficava do lado de fora da parede. Aqui a checagem
; espera até haver alguém em campo, e, sozinho, com o pé no chão (o ponto seguro é o último chão: no
; ar ele ainda é o de fora). Também espera o Nightcrawler pousar de um teleporte (se ele parar na
; parede, volta para onde saiu).

; Os estados cobertos: o link e o movem da entrada.
        hookjmp $0E9E68, PortaoHolograma, 6     ; cena 6: Hologram_WaitPlayersInArena
        hookjmp $0EC740, PortaoElevador, 6      ; cena 6: CoreElevator_CarriesAllPlayers
        hookjmp $0DC816, PortaoBarreira, 8      ; cena 7: Barrier_StateWatch
        hook    $0DC864, LadoBarreira, 20       ; cena 7: idem, de que lado o jogador veio
        hookjmp $010B3C, PortaoAcolyte, 8       ; cena 11: BigAcolyte_ActWaitPlayers
        hookjmp $122F64, PortaoBigBio, 8        ; cena 35: BigBio_StateWaitPlayers
        hookjmp $095CB2, PortaoXClone, 8        ; cena 43: XClone_StateWaitPlayers
        hookjmp $09B6A2, PortaoGarra, 8         ; cena 43: BroodClaw_StateDropClone
        hookjmp $05C3C2, TuskEsperaP1, 6        ; cena 19: Tusk_StateWaitP1Platform
        hookjmp $05C3EE, TuskEsperaP2, 6        ; cena 19: Tusk_StateWaitP2Platform
        hook    $112D34, MergulhoDeathbird, 6   ; cena 37: Deathbird_StateDiveLow, sub.l d1,d0 / moveq / cmp.l
        hook    $121AAE, BigBioSemNinguem, 6    ; cena 35: BigBio_Draw, move.w #1,g_SceneExitTimer

        novo
PortaoHolograma:
        bsr.w   PodeFechar
        beq.w   EsperaPortao
        link    a6,#0
        move.l  a4,-(a7)
        jmp     ($0E9E6E).l
PortaoElevador:                         ; devolve d0 = 1 se leva todos: sem ninguém em campo não leva
        bsr.w   AlguemEmCampo
        beq.w   EsperaPortao
        link    a6,#0
        move.l  a4,-(a7)
        jmp     ($0EC746).l
PortaoBarreira:
        bsr.w   PodeFechar
        beq.w   EsperaPortao
        link    a6,#0
        movem.l d5-d7/a3-a4,-(a7)
        jmp     ($0DC81E).l
; O jogo anota "de que lado ele veio" (+$90) na primeira vez que um jogador fica na altura da barreira.
; Quem já tinha passado (teleporte pelo piso, ou por baixo da barreira de x 2096) ficava com o lado
; trocado, e ela fechava na volta, trancando o caminho. As 4 barreiras com gatilho são passagem
; obrigatória: vem-se da direita em x 2096, 1360 e 399 (+1), da esquerda em 1968 (-1). a4 = barreira.
LadoBarreira:
        bsr.w   ModLigado
        beq.s   .fixo
        cmp.w   ($10,a4),d7             ; o original: pelo lado em que está agora
        bra.s   .poe
.fixo:  cmpi.w  #1968,($10,a4)
        beq.s   .esq
        bra.s   .dir
.poe:   ble.s   .esq
.dir:   move.w  #1,($90,a4)
        rts
.esq:   move.w  #-1,($90,a4)
        rts
; O mergulho baixo do Deathbird acaba a 100 px do topo da câmera. Se ela descia no meio (pulo do jogador),
; ele chegava ao fundo do arco antes disso, subia e nunca mais voltava: a fase não acabava (no original
; também, mas lá a morte recarrega a fase). Agora o fundo do arco (velocidade y <= 0) também vale.
; Devolve as flags do cmp.l d0,d1 com d1 = 100 (menor = acabou o mergulho). a4 = Deathbird.
MergulhoDeathbird:
        sub.l   d1,d0
        bsr.w   ModLigado
        bne.s   .cmp
        tst.w   ($18,a4)
        bgt.s   .cmp
        moveq   #101,d0
.cmp:   moveq   #100,d1
        cmp.l   d0,d1
        rts
PortaoAcolyte:
        bsr.w   PodeFechar
        beq.w   EsperaPortao
        link    a6,#-2
        movem.l d4-d7/a3-a4,-(a7)
        jmp     ($010B44).l
PortaoBigBio:
        bsr.w   PodeFechar
        beq.w   EsperaPortao
        link    a6,#-4
        movem.l d3/d5-d7/a3-a4,-(a7)
        jmp     ($122F6C).l
PortaoXClone:
        bsr.w   PodeFechar
        beq.w   EsperaPortao
        link    a6,#-6
        movem.l d4-d7/a3-a4,-(a7)
        jmp     ($095CBA).l
PortaoGarra:
        bsr.w   PodeFechar
        beq.w   EsperaPortao
        link    a6,#-$14
        movem.l d6-d7/a3-a4,-(a7)
        jmp     ($09B6AA).l

EsperaPortao:                           ; o estado (+$5C) continua o mesmo: tenta de novo no próximo quadro
        moveq   #0,d0
        rts

; Z = 0 se a arena pode fechar agora (ou se o mod está desligado). Só mexe em d0-d1/a0-a1.
PodeFechar:
        bsr     ModLigado
        bne.s   .sim
        movem.l d7/a4,-(sp)
        moveq   #0,d1                   ; quantos em campo
        moveq   #1,d7
.cada:  bsr     ObjJogador
        bsr     EmJogo
        beq.s   .prox
        addq.w  #1,d1
        movea.l a4,a1
        cmpi.l  #CLASSE_NC,(a4)
        bne.s   .prox
        cmpi.b  #NC_ARMADA,(NC_VIGIA,a4)
        beq.s   .nao
.prox:  dbf     d7,.cada
        tst.w   d1
        beq.s   .nao
        cmpi.w  #1,d1
        bne.s   .ok
        btst    #4,(4,a1)               ; +4 $1000 = no ar
        bne.s   .nao
.ok:    movem.l (sp)+,d7/a4
.sim:   moveq   #1,d0
        rts
.nao:   movem.l (sp)+,d7/a4
        moveq   #0,d0
        rts

; Z = 0 se há jogador vivo em campo (ou se o mod está desligado)
AlguemEmCampo:
        bsr     ModLigado
        bne.s   .sim
        movem.l d7/a4,-(sp)
        moveq   #1,d7
.cada:  bsr     ObjJogador
        bsr     EmJogo
        bne.s   .tem
        dbf     d7,.cada
.tem:   movem.l (sp)+,d7/a4
        tst.b   d0
        rts
.sim:   moveq   #1,d0
        rts

; Tusk (cena 19): com um na plataforma ele espera o outro, sem saída se o outro deixou o jogo (REMOVE
; 2P, ou morreu sem X-Men livre). Se quem falta não está em campo, volta ao estado anterior, que
; começa a luta com quem estiver na plataforma.
TuskEsperaP1:
        lea     (J_P1).w,a0
        bsr.s   TuskFalta
        beq.s   TuskVolta
        link    a6,#0
        move.l  a4,-(a7)
        jmp     ($05C3C8).l
TuskEsperaP2:
        lea     (J_P2).w,a0
        bsr.s   TuskFalta
        beq.s   TuskVolta
        link    a6,#0
        move.l  a4,-(a7)
        jmp     ($05C3F4).l
TuskVolta:
        movea.l (4,sp),a0
        move.l  #$05C324,($5C,a0)       ; Tusk_StateBoulderRain
        moveq   #0,d0
        rts
TuskFalta:                              ; Z = 1 se o jogador a0 não está em campo
        move.l  a4,-(sp)
        movea.l a0,a4
        bsr     EmJogo
        movea.l (sp)+,a4
        tst.b   d0
        rts

; BigBio_Draw acaba a cena na hora em que não há ninguém vivo: com a troca isso pulava para a fase
; seguinte sem vencer o chefe. Quem decide é o MorteFim.
BigBioSemNinguem:
        bsr     ModLigado
        beq.s   .fim
        move.w  #1,(J_FIMCENA).w
.fim:   rts
        fimnovo

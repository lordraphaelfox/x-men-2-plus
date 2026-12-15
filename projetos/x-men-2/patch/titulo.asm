; ---------------------------------------------------------------------------
; Passo 8: tela de título "CLONE WARS PLUS" e crédito do mod (Cerebro_PlayIntro, $65E6C).
; - "CLONE WARS" é o quadro 1 de Art_CerebroSpr (jt[440], $DE2(a5)), ampliado por software
;   (Cerebro_BigSprite*) de x 160 até x $48. A definição nova (titulo_plus.inc, gerar_titulo.py) tem
;   240 px; o ponteiro da tabela de saltos passa a apontar para ela, e o fim da ampliação vai para
;   x $28 (40): na tela, 40..279, centrado e dentro da 4:3 no Wide.
; - Tiles reservados para o sprite ampliado: $2C -> $40 (240x16 = 60 tiles). VRAM $5DC..$61B; no
;   título nada usa $608..$63F (a fonte de PRESS START começa em $640).
; - "DEVELOPED BY  HEADGAMES, INC." (plano A, linha 21, coluna TextWinLeft+1) vira
;   "MOD BY STEVEMAUCARATER - 2026", também 29 letras: mesmo lugar (colunas 6..34 da janela 5..34).
; Os remendos de código trocam só opcode e imediato (4 bytes) e deixam o deslocamento: o aviso de "meio de
; instrução" do mdpatch é esperado.
        remendo $FE4,4                  ; jt[440]: jmp Art_CerebroSpr
        dc.l    ArteCerebroPlus
        fimremendo
        remendo $664A0,6                ; move.w #$2C,-$1E0(a6): tiles do sprite ampliado
        dc.w    $3D7C,$0040,$FE20
        fimremendo
        remendo $664B2,4                ; addi.w #$2C,g_VramTileCursor
        dc.w    $066D,$0040
        fimremendo
        remendo $664EE,4                ; move.w #$48,-$20(a6): x final da ampliação
        dc.w    $3D7C,$0028
        fimremendo
        remendo $666C4,4                ; move.w #$48,-$20(a6): subida final (x de chegada)
        dc.w    $3D7C,$0028
        fimremendo
        remendo $666D0,4                ; move.w #$48,-$26(a6): subida final (x de partida)
        dc.w    $3D7C,$0028
        fimremendo
        remendo $66B04,30               ; Str_DevelopedByHeadgamesInc
        dc.b    "MOD BY STEVEMAUCARATER - 2026",0
        fimremendo

        novo
        include "titulo_plus.inc"
        fimnovo

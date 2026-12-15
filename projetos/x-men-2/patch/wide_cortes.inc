; Gerado por patch/gerar_wide.py: não editar à mão.

WSV_ESQ20                equ     $FFFF40   ; word -0x20 -1*M
WSV_DIR                  equ     $FFFF42   ; word 0x140 +1*M
WSV_ESQ20L               equ     $FFFF44   ; long -0x20 -1*M
WSV_DIRL                 equ     $FFFF48   ; long 0x140 +1*M
WSV_ESQ8L                equ     $FFFF4C   ; long -0x8 -1*M
WSV_ESQ10L               equ     $FFFF50   ; long -0x10 -1*M
WSV_ESQ8                 equ     $FFFF54   ; word -0x8 -1*M
WSV_HESQ                 equ     $FFFF56   ; word 0x60 -1*M
WSV_HDIR                 equ     $FFFF58   ; word 0x1c0 +1*M
WSV_SPRDRAW              equ     $FFFF5A   ; long 0x140 +0*M
WSV_WFFFFFF80_M1         equ     $FFFF5E   ; word -0x80 -1*M
WSV_WFFFFFF00_M1         equ     $FFFF60   ; word -0x100 -1*M
WSV_W240_P1              equ     $FFFF62   ; word 0x240 +1*M
WSV_WFFFFFF9C_M1         equ     $FFFF64   ; word -0x64 -1*M
WSV_W1A4_P1              equ     $FFFF66   ; word 0x1a4 +1*M
WSV_WFFFFFFA6_M1         equ     $FFFF68   ; word -0x5a -1*M
WSV_W19A_P1              equ     $FFFF6A   ; word 0x19a +1*M
WSV_WA5_M1               equ     $FFFF6C   ; word 0xa5 -1*M
WSV_W8F_M1               equ     $FFFF6E   ; word 0x8f -1*M
WSV_W97_M1               equ     $FFFF70   ; word 0x97 -1*M
WSV_W17A_P1              equ     $FFFF72   ; word 0x17a +1*M
WSV_W1A1_P1              equ     $FFFF74   ; word 0x1a1 +1*M
WSV_W16D_P1              equ     $FFFF76   ; word 0x16d +1*M
WSV_W191_P1              equ     $FFFF78   ; word 0x191 +1*M
WSV_ESTREITO             equ     $FFFF7A   ; word 0x1 +0*M
WSV_WB8_M2               equ     $FFFF7C   ; word 0xb8 -2*M

        remendo $0175A8, 4               ; cmpi.w #0xffe0,d6
        cmp.w   (WSV_ESQ20).w,d6
        fimremendo
        remendo $0175AE, 4               ; cmpi.w #0x140,d6
        cmp.w   (WSV_DIR).w,d6
        fimremendo
        remendo $017616, 6               ; moveq #-32,d2 / cmp.l d0,d2 / Bcc
        cmp.l   (WSV_ESQ20L).w,d0
        dc.w    $6F64             ; Bcc trocado (6C64)
        fimremendo
        remendo $017624, 6               ; cmpi.l #0x140,d0
        cmp.l   (WSV_DIRL).w,d0
        nop
        fimremendo
        remendo $01C362, 4               ; cmpi.w #0xffe0,d6
        cmp.w   (WSV_ESQ20).w,d6
        fimremendo
        remendo $01C368, 4               ; cmpi.w #0x140,d6
        cmp.w   (WSV_DIR).w,d6
        fimremendo
        remendo $026C42, 6               ; cmpi.l #0x140,d7
        cmp.l   (WSV_DIRL).w,d7
        nop
        fimremendo
        remendo $037D76, 6               ; moveq #-8,d0 / cmp.l d4,d0 / Bcc
        cmp.l   (WSV_ESQ8L).w,d4
        dc.w    $6F50             ; Bcc trocado (6C50)
        fimremendo
        remendo $037D7C, 6               ; cmpi.l #0x140,d4
        cmp.l   (WSV_DIRL).w,d4
        nop
        fimremendo
        remendo $037DCC, 6               ; moveq #-8,d0 / cmp.l d5,d0 / Bcc
        cmp.l   (WSV_ESQ8L).w,d5
        dc.w    $6F50             ; Bcc trocado (6C50)
        fimremendo
        remendo $037DD2, 6               ; cmpi.l #0x140,d5
        cmp.l   (WSV_DIRL).w,d5
        nop
        fimremendo
        remendo $039EDA, 6               ; moveq #-32,d0 / cmp.l d6,d0 / Bcc
        cmp.l   (WSV_ESQ20L).w,d6
        dc.w    $6F64             ; Bcc trocado (6C64)
        fimremendo
        remendo $039EE0, 6               ; cmpi.l #0x140,d6
        cmp.l   (WSV_DIRL).w,d6
        nop
        fimremendo
        remendo $03A364, 6               ; moveq #-32,d0 / cmp.l d6,d0 / Bcc
        cmp.l   (WSV_ESQ20L).w,d6
        dc.w    $6F64             ; Bcc trocado (6C64)
        fimremendo
        remendo $03A36A, 6               ; cmpi.l #0x140,d6
        cmp.l   (WSV_DIRL).w,d6
        nop
        fimremendo
        remendo $03A3FE, 6               ; moveq #-32,d0 / cmp.l d6,d0 / Bcc
        cmp.l   (WSV_ESQ20L).w,d6
        dc.w    $6F64             ; Bcc trocado (6C64)
        fimremendo
        remendo $03A404, 6               ; cmpi.l #0x140,d6
        cmp.l   (WSV_DIRL).w,d6
        nop
        fimremendo
        remendo $03A47A, 6               ; moveq #-32,d0 / cmp.l d6,d0 / Bcc
        cmp.l   (WSV_ESQ20L).w,d6
        dc.w    $6F64             ; Bcc trocado (6C64)
        fimremendo
        remendo $03A480, 6               ; cmpi.l #0x140,d6
        cmp.l   (WSV_DIRL).w,d6
        nop
        fimremendo
        remendo $04E472, 4               ; cmpi.w #0x140,d4
        cmp.w   (WSV_DIR).w,d4
        fimremendo
        remendo $04E58E, 4               ; cmpi.w #0x140,d7
        cmp.w   (WSV_DIR).w,d7
        fimremendo
        remendo $04E6EC, 4               ; cmpi.w #0x140,d6
        cmp.w   (WSV_DIR).w,d6
        fimremendo
        remendo $077A3E, 6               ; moveq #-16,d0 / cmp.l d7,d0 / Bcc
        cmp.l   (WSV_ESQ10L).w,d7
        dc.w    $6D00             ; Bcc trocado (6E00)
        fimremendo
        remendo $077A46, 6               ; cmpi.l #0x140,d7
        cmp.l   (WSV_DIRL).w,d7
        nop
        fimremendo
        remendo $077B6A, 6               ; moveq #-8,d0 / cmp.l d7,d0 / Bcc
        cmp.l   (WSV_ESQ8L).w,d7
        dc.w    $6D00             ; Bcc trocado (6E00)
        fimremendo
        remendo $077B72, 6               ; cmpi.l #0x140,d7
        cmp.l   (WSV_DIRL).w,d7
        nop
        fimremendo
        remendo $077C44, 6               ; moveq #-8,d0 / cmp.l d7,d0 / Bcc
        cmp.l   (WSV_ESQ8L).w,d7
        dc.w    $6D52             ; Bcc trocado (6E52)
        fimremendo
        remendo $077C4A, 6               ; cmpi.l #0x140,d7
        cmp.l   (WSV_DIRL).w,d7
        nop
        fimremendo
        remendo $0ABF98, 6               ; moveq #-32,d1 / cmp.l d5,d1 / Bcc
        cmp.l   (WSV_ESQ20L).w,d5
        dc.w    $6F76             ; Bcc trocado (6C76)
        fimremendo
        remendo $0ABF9E, 6               ; cmpi.l #0x140,d5
        cmp.l   (WSV_DIRL).w,d5
        nop
        fimremendo
        remendo $0BAA7E, 4               ; cmpi.w #0xffe0,d5
        cmp.w   (WSV_ESQ20).w,d5
        fimremendo
        remendo $0BAA84, 4               ; cmpi.w #0x140,d5
        cmp.w   (WSV_DIR).w,d5
        fimremendo
        remendo $0BAB54, 4               ; cmpi.w #0xffe0,d5
        cmp.w   (WSV_ESQ20).w,d5
        fimremendo
        remendo $0BAB5A, 4               ; cmpi.w #0x140,d5
        cmp.w   (WSV_DIR).w,d5
        fimremendo
        remendo $0BAC76, 4               ; cmpi.w #0xffe0,d5
        cmp.w   (WSV_ESQ20).w,d5
        fimremendo
        remendo $0BAC7C, 4               ; cmpi.w #0x140,d5
        cmp.w   (WSV_DIR).w,d5
        fimremendo
        remendo $0BAD9A, 4               ; cmpi.w #0xffe0,d5
        cmp.w   (WSV_ESQ20).w,d5
        fimremendo
        remendo $0BADA2, 4               ; cmpi.w #0x140,d5
        cmp.w   (WSV_DIR).w,d5
        fimremendo
        remendo $0BEBF2, 4               ; cmpi.w #0xffe0,d7
        cmp.w   (WSV_ESQ20).w,d7
        fimremendo
        remendo $0BEBF8, 4               ; cmpi.w #0x140,d7
        cmp.w   (WSV_DIR).w,d7
        fimremendo
        remendo $0BF700, 6               ; moveq #-32,d0 / cmp.l d6,d0 / Bcc
        cmp.l   (WSV_ESQ20L).w,d6
        dc.w    $6F5E             ; Bcc trocado (6C5E)
        fimremendo
        remendo $0BF706, 6               ; cmpi.l #0x140,d6
        cmp.l   (WSV_DIRL).w,d6
        nop
        fimremendo
        remendo $0BFEA8, 6               ; moveq #-32,d2 / cmp.l d1,d2 / Bcc
        cmp.l   (WSV_ESQ20L).w,d1
        dc.w    $6F66             ; Bcc trocado (6C66)
        fimremendo
        remendo $0BFEB4, 6               ; cmpi.l #0x140,d0
        cmp.l   (WSV_DIRL).w,d0
        nop
        fimremendo
        remendo $0BFF16, 6               ; moveq #-32,d1 / cmp.l d0,d1 / Bcc
        cmp.l   (WSV_ESQ20L).w,d0
        dc.w    $6F66             ; Bcc trocado (6C66)
        fimremendo
        remendo $0BFF1E, 6               ; cmpi.l #0x140,d0
        cmp.l   (WSV_DIRL).w,d0
        nop
        fimremendo
        remendo $11833C, 4               ; cmpi.w #0xffe0,d6
        cmp.w   (WSV_ESQ20).w,d6
        fimremendo
        remendo $118342, 4               ; cmpi.w #0x140,d6
        cmp.w   (WSV_DIR).w,d6
        fimremendo
        remendo $11BF24, 4               ; cmpi.w #0xffe0,d7
        cmp.w   (WSV_ESQ20).w,d7
        fimremendo
        remendo $11BF2A, 4               ; cmpi.w #0x140,d7
        cmp.w   (WSV_DIR).w,d7
        fimremendo
        remendo $11BFF2, 4               ; cmpi.w #0xffe0,d7
        cmp.w   (WSV_ESQ20).w,d7
        fimremendo
        remendo $11BFF8, 4               ; cmpi.w #0x140,d7
        cmp.w   (WSV_DIR).w,d7
        fimremendo
        remendo $11C0C0, 4               ; cmpi.w #0xffe0,d7
        cmp.w   (WSV_ESQ20).w,d7
        fimremendo
        remendo $11C0C6, 4               ; cmpi.w #0x140,d7
        cmp.w   (WSV_DIR).w,d7
        fimremendo
        remendo $11EA82, 6               ; moveq #-32,d1 / cmp.l d0,d1 / Bcc
        cmp.l   (WSV_ESQ20L).w,d0
        dc.w    $6F00             ; Bcc trocado (6C00)
        fimremendo
        remendo $11EA96, 6               ; cmpi.l #0x140,d0
        cmp.l   (WSV_DIRL).w,d0
        nop
        fimremendo
        remendo $11EB68, 6               ; moveq #-32,d1 / cmp.l d0,d1 / Bcc
        cmp.l   (WSV_ESQ20L).w,d0
        dc.w    $6F00             ; Bcc trocado (6C00)
        fimremendo
        remendo $11EB7C, 6               ; cmpi.l #0x140,d0
        cmp.l   (WSV_DIRL).w,d0
        nop
        fimremendo
        remendo $11EC42, 6               ; moveq #-32,d1 / cmp.l d0,d1 / Bcc
        cmp.l   (WSV_ESQ20L).w,d0
        dc.w    $6F00             ; Bcc trocado (6C00)
        fimremendo
        remendo $11EC56, 6               ; cmpi.l #0x140,d0
        cmp.l   (WSV_DIRL).w,d0
        nop
        fimremendo
        remendo $121C02, 6               ; moveq #-32,d1 / cmp.l d0,d1 / Bcc
        cmp.l   (WSV_ESQ20L).w,d0
        dc.w    $6F00             ; Bcc trocado (6C00)
        fimremendo
        remendo $121C16, 6               ; cmpi.l #0x140,d0
        cmp.l   (WSV_DIRL).w,d0
        nop
        fimremendo
        remendo $13769C, 6               ; moveq #-8,d0 / cmp.l d6,d0 / Bcc
        cmp.l   (WSV_ESQ8L).w,d6
        dc.w    $6F5C             ; Bcc trocado (6C5C)
        fimremendo
        remendo $1376A2, 6               ; cmpi.l #0x140,d6
        cmp.l   (WSV_DIRL).w,d6
        nop
        fimremendo
        remendo $13DC42, 4               ; cmpi.w #0xffe0,d6
        cmp.w   (WSV_ESQ20).w,d6
        fimremendo
        remendo $13DC48, 4               ; cmpi.w #0x140,d6
        cmp.w   (WSV_DIR).w,d6
        fimremendo
        remendo $13E1C8, 4               ; cmpi.w #0xffe0,d6
        cmp.w   (WSV_ESQ20).w,d6
        fimremendo
        remendo $13E1CE, 4               ; cmpi.w #0x140,d6
        cmp.w   (WSV_DIR).w,d6
        fimremendo
        remendo $13E77E, 4               ; cmpi.w #0xffe0,d6
        cmp.w   (WSV_ESQ20).w,d6
        fimremendo
        remendo $13E784, 4               ; cmpi.w #0x140,d6
        cmp.w   (WSV_DIR).w,d6
        fimremendo
        remendo $13EE86, 4               ; cmpi.w #0xffe0,d6
        cmp.w   (WSV_ESQ20).w,d6
        fimremendo
        remendo $13EE8C, 4               ; cmpi.w #0x140,d6
        cmp.w   (WSV_DIR).w,d6
        fimremendo
        remendo $158B9C, 4               ; cmpi.w #0xfff8,d6
        cmp.w   (WSV_ESQ8).w,d6
        fimremendo
        remendo $158BA2, 4               ; cmpi.w #0x140,d6
        cmp.w   (WSV_DIR).w,d6
        fimremendo
        remendo $158CFE, 4               ; cmpi.w #0xfff8,d6
        cmp.w   (WSV_ESQ8).w,d6
        fimremendo
        remendo $158D06, 4               ; cmpi.w #0x140,d6
        cmp.w   (WSV_DIR).w,d6
        fimremendo
        remendo $1FB6D6, 4               ; cmpi.w #0x60,d7
        cmp.w   (WSV_HESQ).w,d7
        fimremendo
        remendo $1FB6DC, 4               ; cmpi.w #0x1c0,d7
        cmp.w   (WSV_HDIR).w,d7
        fimremendo
        remendo $1FB9B8, 4               ; cmpi.w #0x60,d7
        cmp.w   (WSV_HESQ).w,d7
        fimremendo
        remendo $1FB9BE, 4               ; cmpi.w #0x1c0,d7
        cmp.w   (WSV_HDIR).w,d7
        fimremendo
        remendo $1FBC76, 4               ; cmpi.w #0x60,d7
        cmp.w   (WSV_HESQ).w,d7
        fimremendo
        remendo $1FBC7C, 4               ; cmpi.w #0x1c0,d7
        cmp.w   (WSV_HDIR).w,d7
        fimremendo
        remendo $1FBE20, 4               ; cmpi.w #0x60,d7
        cmp.w   (WSV_HESQ).w,d7
        fimremendo
        remendo $1FBE26, 4               ; cmpi.w #0x1c0,d7
        cmp.w   (WSV_HDIR).w,d7
        fimremendo
        remendo $1FD5A0, 4               ; cmpi.w #0x60,d6
        cmp.w   (WSV_HESQ).w,d6
        fimremendo
        remendo $1FD5A6, 4               ; cmpi.w #0x1c0,d6
        cmp.w   (WSV_HDIR).w,d6
        fimremendo
        remendo $1FB3EA, 6               ; add.l #0x140,d1
        add.l   (WSV_SPRDRAW).w,d1
        nop
        fimremendo
        remendo $1FB4E6, 6               ; add.l #0x140,d1
        add.l   (WSV_SPRDRAW).w,d1
        nop
        fimremendo
        remendo $05B750, 6               ; cmpi.l #0x140,d0
        cmp.l   (WSV_DIRL).w,d0
        nop
        fimremendo
        remendo $05B8E2, 6               ; cmpi.l #0x140,d0
        cmp.l   (WSV_DIRL).w,d0
        nop
        fimremendo
        remendo $05B9A6, 6               ; add.l #0x140,d4
        add.l   (WSV_DIRL).w,d4
        nop
        fimremendo
        remendo $05BE14, 6               ; cmpi.l #0x140,d0
        cmp.l   (WSV_DIRL).w,d0
        nop
        fimremendo
        remendo $081D74, 6               ; add.l #0x140,d0
        add.l   (WSV_DIRL).w,d0
        nop
        fimremendo
        remendo $0BFA20, 6               ; add.l #0x140,d0
        add.l   (WSV_DIRL).w,d0
        nop
        fimremendo
        remendo $11D2E8, 6               ; add.l #0x140,d0
        add.l   (WSV_DIRL).w,d0
        nop
        fimremendo
        remendo $1340F0, 6               ; add.l #0x140,d0
        add.l   (WSV_DIRL).w,d0
        nop
        fimremendo
        remendo $1F1A50, 6               ; cmpi.l #0x140,d0
        cmp.l   (WSV_DIRL).w,d0
        nop
        fimremendo
        remendo $1F9BCC, 6               ; janela 0 esq #0xff80
        move.w  (WSV_WFFFFFF80_M1).w,(-13734,a5)
        fimremendo
        remendo $1F9BD2, 6               ; janela 0 dir #0x1c0
        move.w  (WSV_HDIR).w,(-13736,a5)
        fimremendo
        remendo $1F9BE4, 6               ; janela 1 esq #0xff00
        move.w  (WSV_WFFFFFF00_M1).w,(-13742,a5)
        fimremendo
        remendo $1F9BEA, 6               ; janela 1 dir #0x240
        move.w  (WSV_W240_P1).w,(-13744,a5)
        fimremendo
        remendo $1F9BFC, 6               ; janela 2 esq #0xff9c
        move.w  (WSV_WFFFFFF9C_M1).w,(-13760,a5)
        fimremendo
        remendo $1F9C02, 6               ; janela 2 dir #0x1a4
        move.w  (WSV_W1A4_P1).w,(-13762,a5)
        fimremendo
        remendo $1F9C14, 6               ; janela 3 esq #0xffa6
        move.w  (WSV_WFFFFFFA6_M1).w,(-13752,a5)
        fimremendo
        remendo $1F9C1A, 6               ; janela 3 dir #0x19a
        move.w  (WSV_W19A_P1).w,(-13754,a5)
        fimremendo
        remendo $1FA204, 6               ; move.w #0xa5,(0x6,a0)
        move.w  (WSV_WA5_M1).w,(6,a0)
        fimremendo
        remendo $1FA24A, 6               ; move.w #0x8f,(0x6,a0)
        move.w  (WSV_W8F_M1).w,(6,a0)
        fimremendo
        remendo $1FA28C, 6               ; move.w #0x97,(0x6,a0)
        move.w  (WSV_W97_M1).w,(6,a0)
        fimremendo
        remendo $1FA306, 6               ; move.w #0x17a,(0x6,a0)
        move.w  (WSV_W17A_P1).w,(6,a0)
        fimremendo
        remendo $1FA34C, 6               ; move.w #0x1a1,(0x6,a0)
        move.w  (WSV_W1A1_P1).w,(6,a0)
        fimremendo
        remendo $1FA390, 6               ; move.w #0x1a1,(0x6,a0)
        move.w  (WSV_W1A1_P1).w,(6,a0)
        fimremendo
        remendo $1FA3F4, 6               ; move.w #0x16d,(0x6,a0)
        move.w  (WSV_W16D_P1).w,(6,a0)
        fimremendo
        remendo $1FA434, 6               ; move.w #0x191,(0x6,a0)
        move.w  (WSV_W191_P1).w,(6,a0)
        fimremendo
        remendo $1F98DE, 6               ; faixa estreita (1 normal, 0 Wide)
        move.b  (WSV_ESTREITO+1).w,(-5104,a5)
        fimremendo
        remendo $1F5AC0, 6               ; faixa estreita (1 normal, 0 Wide)
        move.b  (WSV_ESTREITO+1).w,(-5102,a5)
        fimremendo
        remendo $0FCC72, 6               ; faixa estreita (1 normal, 0 Wide)
        move.b  (WSV_ESTREITO+1).w,(-5102,a5)
        fimremendo
        remendo $15F272, 4               ; margem do streamer $B8 - 2M
        move.w  (WSV_WB8_M2).w,d2
        fimremendo
        remendo $15F346, 4               ; margem do streamer $B8 - 2M
        move.w  (WSV_WB8_M2).w,d2
        fimremendo

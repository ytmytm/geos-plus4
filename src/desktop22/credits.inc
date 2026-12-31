; Preserve the English credits and the attribution for the Plus/4 kernel.
.macro line col, row, label
    .byte DBTXTSTR,col,row
    .word label
.endmacro

doInfoGEOS:
    ldx #>dbox_InfoGEOS
    lda #<dbox_InfoGEOS
    jmp openDlgBox
dbox_InfoGEOS:
    .byte %10000001
    line 25,16,dbtx_Kernal
    line 20,27,dbtx_Author1
    line 22,37,dbtx_Author2
    line 35,51,conversion
    line 62,61,converter
    line 6,75,dbtx_Copyright
    line 17,86,enhanced
    .byte DBSYSOPV,NULL
conversion: .byte "Converted to Plus/4 by:",NULL
converter: .byte "Oluf Heinrichsen",NULL
enhanced:
    .byte "Enhanced in 2026 by Maciej Witkowiak",NULL

doInfoDTop:
    ldx #>dbox_InfoDTOP
    lda #<dbox_InfoDTOP
    jmp openDlgBox
dbox_InfoDTOP:
    .byte %10000001
    line 24,12,dbtx_DeskTop
    line 22,22,dbtx_Author1
    line 29,32,dbtx_Update
    line 16,42,dbtx_Author3
    line 24,54,dbtx_Update2
    line 60,64,dbtx_Author4
    line 6,76,dbtx_Copyright
    line 17,86,enhanced
    .byte DBSYSOPV,NULL

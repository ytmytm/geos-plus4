.macro exchangeByte table
    lda table,x
    pha
    lda table,y
    sta table,x
    pla
    sta table,y
.endmacro
exchange:
    exchangeByte profiles-8
    exchangeByte _driveType
    exchangeByte _turboFlags
    exchangeByte driveData
    jmp success

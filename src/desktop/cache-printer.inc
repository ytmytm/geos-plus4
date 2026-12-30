cachePrinter:
    lda PRINTER_BANK
    beq done
    ; A failed replacement must never return the previous driver.
    LoadW GetFile+1, DISK_GET_FILE
    LoadW r6, PrntFilename
    jsr FindFile
    bnex done
    stx r9L
    LoadB r9H, >dirEntryBuf
    jsr GetFHdrInfo
    bnex done
    lda r7L
    bne done
    lda r7H
    cmp #>PRINTBASE
    bne done
    LoadW r2, $0640
    jsr ReadFile
    bnex done
    ldy PRINTER_BANK
    lda #STORE_PRINTER
    php
    sei
    jsr CALL_SERVICE
    plp
done:
    rts

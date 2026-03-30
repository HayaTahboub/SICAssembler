SUM         START       4000
FTRST       LDX         ZERO
            LDA         ZERO     ,hs
. ha
LOOP        ADD         TABLE,X    
            TIX         COUNT
            JLT         LOOP     
            RSUB
TABLE       RESB         4096
COUNT       RESW         1
ZERO        WORD         0
TOTAL       RESW         1
            END          FIRST                             

    
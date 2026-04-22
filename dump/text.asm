
	USER TEXT SEGMENT
[0x00400000]	0x20080005  addi $8, $0, 5                  ; 1: addi $t0, $zero, 5
[0x00400004]	0x20090007  addi $9, $0, 7                  ; 2: addi $t1, $zero, 7
[0x00400008]	0x01091020  add $2, $8, $9                  ; 3: add  $v0, $t0, $t1
[0x0040000c]	0xac020000  sw $2, 0($0)                    ; 4: sw   $v0, 0($zero)

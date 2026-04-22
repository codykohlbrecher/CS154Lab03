addi $t0, $zero, 5
addi $t1, $zero, 7
add  $v0, $t0, $t1
sw   $v0, 0($zero)
beq  $zero, $zero, -1

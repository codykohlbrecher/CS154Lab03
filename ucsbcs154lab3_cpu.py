import pyrtl
# ucsbcs154lab3
# All Rights Reserved
# Copyright (c) 2023 Regents of the University of California
# Distribution Prohibited
# Initialize your memblocks here:
i_mem = pyrtl.MemBlock(bitwidth=32, addrwidth=32, name='i_mem', asynchronous=True)
d_mem = pyrtl.MemBlock(bitwidth=32, addrwidth=32, name='d_mem', asynchronous=True)
rf = pyrtl.MemBlock(bitwidth=32, addrwidth=32, name='rf', asynchronous=True)
# When working on large designs, such as this CPU implementation, it is
# useful to partition your design into smaller, reusable, hardware
# blocks. We have indicated where you should put different hardware blocks
# to help you get write your CPU design. You have already worked on some
# parts of this logic in prior labs, like the decoder and alu.
## DECODER
# decode the instruction
#fetch
pc = pyrtl.Register(bitwidth=32, name='pc')

instruction = i_mem[pc]
#decode
op   = instruction[26:32]
rs   = instruction[21:26]
rt   = instruction[16:21]
rd   = instruction[11:16]
sh   = instruction[6:11]
func = instruction[0:6]
imm  = instruction[0:16]
## CONTROLLER
# define control signals for the following instructions


control_signals = pyrtl.WireVector(bitwidth=10, name='control_signals')
#match op with control signals
with pyrtl.conditional_assignment:
    with op == 0x00:   # rtype
        with func == 0x20:
            control_signals |= 0x280   # ADD
        with func == 0x24:
            control_signals |= 0x281   #AND
        with func == 0x2A:
            control_signals |= 0x284   #SLT
        with pyrtl.otherwise:
            control_signals |= 0x000

    with op == 0x08:
        control_signals |= 0x0A0       #ADDI

    with op == 0x0F:
        control_signals |= 0x0C2       #LUI

    with op == 0x0D:
        control_signals |= 0x0C3       #ORI

    with op == 0x23:
        control_signals |= 0x0A8       #LW

    with op == 0x2B:
        control_signals |= 0x030       # SW

    with op == 0x04:
        control_signals |= 0x105       # BEQ

    with pyrtl.otherwise:
        control_signals |= 0x000

# unpack control signals
alu_op     = control_signals[0:3] #lsb
mem_to_reg = control_signals[3]
mem_write  = control_signals[4]
alu_src    = control_signals[5:7]
regwrite   = control_signals[7]
branch     = control_signals[8]
reg_dst    = control_signals[9] #msb
# add, and, addi, lui, ori, slt, lw, sw, beq
## WRITE REGISTER mux
# create the mux to choose among rd and rt for the write register
write_reg = pyrtl.select(reg_dst, truecase=rd, falsecase=rt)

## READ REGISTER VALUES from the register file
# read the values of rs and rt registers from the register file
rs_val = rf[rs]
rt_val = rf[rt]
## ALU INPUTS
# define the ALU inputs after reading values of rs and rt registers from
# the register file
sign_ext_imm = imm.sign_extended(32)# for ADDI, LW, SW, BEQ 01
zero_ext_imm = imm.zero_extended(32)## for ORI, ANDI 10

alu_a = rs_val

alu_b = pyrtl.WireVector(bitwidth=32, name='alu_b')
with pyrtl.conditional_assignment:
    with alu_src == 0:   # register operand
        alu_b |= rt_val
    with alu_src == 1:   # sign-extended immediate
        alu_b |= sign_ext_imm
    with alu_src == 2:   # zero-extended immediate
        alu_b |= zero_ext_imm
    with pyrtl.otherwise:
        alu_b |= pyrtl.Const(0, bitwidth=32)
# Hint: Think about ALU inputs for instructions that use immediate values
## FIND ALU OUTPUT
# find what the ALU outputs are for the following instructions:
# add, and, addi, lui, ori, slt, lw, sw, beq
# Hint: you want to find both ALU result and zero. Refer the figure in the
# lab document
alu_result = pyrtl.WireVector(bitwidth=32, name='alu_result')

# SLT logic
a_neg = alu_a[31]
b_neg = alu_b[31]
slt_bit = pyrtl.select(
    a_neg ^ b_neg,
    truecase=a_neg,          # negative  less than positive
    falsecase=(alu_a < alu_b) #compare
)

with pyrtl.conditional_assignment:
    with alu_op == 0:   # ADD
        alu_result |= alu_a + alu_b
    with alu_op == 1:   # AND
        alu_result |= alu_a & alu_b
    with alu_op == 2:   # LUI
        alu_result |= pyrtl.concat(imm, pyrtl.Const(0, bitwidth=16))
    with alu_op == 3:   # OR
        alu_result |= alu_a | alu_b
    with alu_op == 4:   # SLT
        alu_result |= pyrtl.concat(pyrtl.Const(0, bitwidth=31), slt_bit)
    with alu_op == 5:   # SUB
        alu_result |= alu_a - alu_b
    with pyrtl.otherwise:
        alu_result |= pyrtl.Const(0, bitwidth=32)

zero = (alu_result == 0)
## DATA MEMORY WRITE
d_mem[alu_result] <<= pyrtl.MemBlock.EnabledWrite(rt_val, mem_write)
# perform the write operation in the data memory. Think about which
# instructions will need to write to the data memory
## REGISTER WRITEBACK
mem_read_data = d_mem[alu_result]
writeback_data = pyrtl.select(mem_to_reg, truecase=mem_read_data, falsecase=alu_result)
# Create the mux to select between ALU result and data memory read.
# Writeback the selected value to the register file in the
# appropriate write register
rf_write_enable = regwrite & (write_reg != 0)
rf[write_reg] <<= pyrtl.MemBlock.EnabledWrite(writeback_data, rf_write_enable)

## PC UPDATE
# finally update the program counter. Pay special attention when updating
# the PC in the case of a branch instruction.
pc_plus_1 = pc + 1
branch_target = pc_plus_1 + sign_ext_imm
take_branch = branch & zero
next_pc = pyrtl.select(take_branch, truecase=branch_target, falsecase=pc_plus_1)

pc.next <<= next_pc
if __name__ == '__main__':
    """
    Here is how you can test your code.

    This is very similar to how the autograder will test your code too.
    1. Write a MIPS program. It can do anything as long as it tests the
    instructions you want to test.
    2. Assemble your MIPS program to convert it to machine code. Save
    this machine code to the "i_mem_init.txt" file. You can use the
    "mips_to_hex.sh" file provided to assemble your MIPS program to
    corresponding hexadecimal instructions.
    You do NOT want to use QtSPIM for this because QtSPIM sometimes
    assembles with errors. Another assembler you can use is the following:
    https://alanhogan.com/asu/assembler.php
    3. Initialize your i_mem (instruction memory).
    4. Run your simulation for N cycles. Your program may run for an unknown
    number of cycles, so you may want to pick a large number for N so you
    can be sure that all instructions of the program are executed.
    5. Test the values in the register file and memory to make sure they are
    what you expect them to be.
    6. (Optional) Debug. If your code didn't produce the values you thought
    they should, then you may want to call sim.render_trace() on a small
    number of cycles to see what's wrong. You can also inspect the memory
    and register file after every cycle if you wish.
    Some debugging tips:
    - Make sure your assembly program does what you think it does! You
    might want to run it in a simulator somewhere else (SPIM, etc)
    before debugging your PyRTL code.
    - Test incrementally. If your code doesn't work on the first try,
    test each instruction one at a time.
    - Make use of the render_trace() functionality. You can use this to
    print all named wires and registers, which is extremely helpful
    for knowing when values are wrong.
    - Test only a few cycles at a time. This way, you don't have a huge
    500 cycle trace to go through!
    """

    # Start a simulation trace
    sim_trace = pyrtl.SimulationTrace()

    # Initialize the i_mem with your instructions.
    i_mem_init = {}
    with open('i_mem_init.txt', 'r') as fin:
        i = 0
        for line in fin.readlines():
            line = line.strip()
            if line == '':
                continue
            i_mem_init[i] = int(line, 16)
            i += 1

    sim = pyrtl.Simulation(tracer=sim_trace, memory_value_map={
        i_mem: i_mem_init
    })

    # Run for an arbitrarily large number of cycles.
    for cycle in range(500):
        sim.step({})

    # Use render_trace() to debug if your code doesn't work.
    # sim_trace.render_trace()

    # You can also print out the register file or memory like so if you want to debug:
    # print(sim.inspect_mem(d_mem))
    # print(sim.inspect_mem(rf))

    # Perform some sanity checks to see if your program worked correctly
    assert(sim.inspect_mem(d_mem)[0] == 10)
    assert(sim.inspect_mem(rf)[8] == 10)  # $v0 = rf[8]
    print('Passed!')

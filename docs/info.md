## How it works

This coprocessor computes direct 3×3, stride-1 convolution with signed INT8 operands. Four multiply-accumulate units process two horizontally adjacent output positions and two output channels. Each chunk reduces four input channels in 36 iterations. Products are registered INT16 values and sums are INT32 values. The host supplies padding and tails and performs bias correction, bias addition, requantization and optional ReLU.

The GPIO interface uses `ui_in[7:0]` for command data and `uo_out[7:0]` for result data. `uio_in[2:0]` carries the opcode and bit 3 carries valid. Output bits `uio_out[4]`, `[5]` and `[6]` indicate ready, busy and result valid. The I/O direction mask is `0x70`. Select the design with `ena=1`. Active-low reset is synchronous to `clk`.

The provider manifest selects Option A, which provides four accumulator contexts per PE, resident weights and horizontal activation reuse. The GF180 clock target is 40 ns (25 MHz). Slow-corner setup and electrical qualification remain open. The dense baseline is retained as a separately testable fallback.

## How to test

Hold reset low across a rising edge, then deassert it. Present opcode, data and valid before a rising edge. A transfer requires `ena && valid && ready`. Read bytes and result valid appear after the accepted read edge.

Send `000 CLEAR`, 48 `001 LOAD_ACT` bytes and 72 `010 LOAD_WEIGHT` bytes. Send `011 COMPUTE` with the fields described below and wait for busy to clear. Read results using `100 READ_RESULT` and an explicit byte address. Results are little-endian in lane order `(position 0, channel 0)`, `(position 0, channel 1)`, `(position 1, channel 0)`, `(position 1, channel 1)`.

Activation patches use HWC order `A[row][column][input_channel]` with dimensions 3×4×4. Weights use `W[kernel_row][kernel_column][input_channel][output_channel]` with dimensions 3×3×4×2. Compute acceptance is E0, issue is E1–E36 and final accumulation is E37. The earliest following command is E38.

For Option A, `COMPUTE` bits `[1:0]` select context 0–3, bit 2 is zero, bit 3 requests horizontal reuse and bits `[7:4]` are zero. Reuse permits 24 activation bytes for two new columns during compute, in 3×2×4 HWC order. Rotation waits for both drain and refill completion. Without reuse, load a fresh 48-byte patch after compute. Weights remain resident. Opcode `110 REPLACE_WEIGHT` invalidates the tile and permits a fresh 72-byte load. `READ_RESULT` data is `context | (byte_index << 3)`, with byte index 0–15 and bit 7 zero. Reads can be repeated or reordered. `CLEAR` resets all contexts and operand validity. Opcodes `101` and `111` are reserved.

Run `make -C test test-all` from the repository root for RTL regression. For an Option A powered netlist, supply `test/gate_level_netlist.v`, set `PDK_ROOT` to its matching GF180 PDK and run `make -C test sim SUITE=option-a GATES=yes`. This pin-only functional test uses a slow simulation clock. STA establishes the operating timing limits.

## External hardware

A host with synchronous parallel GPIO supplies commands, clock and reset and reads results. The intended host is an RP2350-based board. Shuttle-specific board compatibility and voltage-interface requirements remain pending verification.

# How it works

The engine accumulates the dot product of a sequence of signed 8-bit
activations and ternary weights. The accumulator is signed 16-bit and wraps
modulo 65536. A dot product that starts from zero is guaranteed exact for up to
255 legal terms. For a longer exact dot product, use chunks of up to 255 terms
and add the signed partial results in a wider host variable.

## Inputs and outputs

| Pin | Function |
| --- | --- |
| `clk` | Rising-edge clock |
| `rst_n` | Synchronous reset, active low |
| `ena` | Enables clear and accumulation |
| `ui_in[7:0]` | Signed two's-complement activation |
| `uio_in[1:0]` | Weight code. `00` is zero, `01` adds, `10` subtracts, `11` holds |
| `uio_in[2]` | Valid term |
| `uio_in[3]` | Clear the accumulator |
| `uio_in[4]` | Select low byte with zero or high byte with one |
| `uio_in[7:5]` | Unused |
| `uo_out[7:0]` | Selected accumulator byte |
| `uio_out[7:0]`, `uio_oe[7:0]` | Constant zero. The bidirectional pads are inputs |

Every rising edge applies this priority. Reset clears regardless of enable.
With reset inactive, low enable holds the sum. Otherwise clear sets the sum to
zero and discards a simultaneous valid term. With clear inactive, valid applies
the weight operation. Consecutive rising edges with valid high each accept a
term. Byte selection is combinational.

## How to test

1. Verify the host and board pin mapping, I/O voltage, and timing requirements.
   Drive synchronous inputs or control the clock from the host.
2. Set reset low and supply a rising edge, then release reset. With enable high,
   assert clear for one rising edge. Keep clear low during the vector.
3. Present each activation and weight code with valid high before its rising
   edge. Use valid low to pause.
4. After the last term, hold valid and clear low, and keep reset inactive.
   Select and sample each byte after allowing the output to settle. Reassemble
   the result as `lo | (hi << 8)`. Subtract 65536 if the raw result is at
   least 32768.

For example, drive activations 12, −5, −128 and 127 with weight codes 1, 2,
2 and 0. The result is 145, with low byte `0x91` and high byte `0x00`. Run
`python test/ternary_reference.py` to reproduce this result in software.

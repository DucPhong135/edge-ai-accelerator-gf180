"""Pin-only functional checks shared by RTL and the powered GF180 netlist."""

import cocotb
from cocotb.triggers import Timer


async def edge(dut, opcode=None, data=0, reset=False):
    dut.clk.value = 0
    dut.rst_n.value = int(not reset)
    dut.ena.value = 1
    dut.ui_in.value = data & 255
    dut.uio_in.value = 0 if opcode is None else opcode | 8
    await Timer(5, unit="us")
    # Synchronous reset establishes state at the edge. Pre-edge flags can be X.
    before = 0 if reset else int(dut.uio_out.value)
    dut.clk.value = 1
    await Timer(5, unit="us")
    assert int(dut.uio_oe.value) == 0x70
    return before, int(dut.uio_out.value)


async def read_context(dut, context, expected):
    for lane, value in enumerate(expected):
        result = 0
        for byte in range(4):
            _, flags = await edge(dut, 4, context | ((lane * 4 + byte) << 3))
            assert flags & 0x40
            result |= int(dut.uo_out.value) << (byte * 8)
        assert result == value & 0xFFFFFFFF


def reference(image, weights, start):
    return [
        sum(
            image[row][start + position + column][channel]
            * weights[row][column][channel][output]
            for row in range(3)
            for column in range(3)
            for channel in range(4)
        )
        for position in range(2)
        for output in range(2)
    ]


@cocotb.test()
async def signed_contexts_prefetch_and_addressed_reads(dut):
    """Retain weights and context 0 while prefetching context 1's next patch."""
    await edge(dut, reset=True)
    await edge(dut)
    await edge(dut, 0)
    image = [
        [[(row * 47 + column * 19 + channel * 11) % 255 - 127
          for channel in range(4)] for column in range(6)]
        for row in range(3)
    ]
    weights = [
        [[[(row * 43 + column * 31 + channel * 17 + output * 61) % 255 - 127
           for output in range(2)] for channel in range(4)] for column in range(3)]
        for row in range(3)
    ]
    for row in weights:
        for column in row:
            for channel in column:
                for value in channel:
                    before, _ = await edge(dut, 2, value)
                    assert before & 0x10
    for row in image:
        for pixel in row[:4]:
            for value in pixel:
                await edge(dut, 1, value)

    _, flags = await edge(dut, 3, 8)
    assert flags & 0x20
    refill = [value for row in image for pixel in row[4:6] for value in pixel]
    # E1..E24 refill the spare columns while E1..E36 issue products.
    for cycle in range(1, 38):
        opcode = 1 if cycle <= len(refill) else None
        value = refill[cycle - 1] if opcode is not None else 0
        before, flags = await edge(dut, opcode, value)
        if opcode is not None:
            assert before & 0x10
        assert bool(flags & 0x20) == (cycle < 37)
    first = reference(image, weights, 0)
    await read_context(dut, 0, first)

    _, flags = await edge(dut, 3, 1)
    assert flags & 0x20
    for cycle in range(1, 38):
        _, flags = await edge(dut)
        assert bool(flags & 0x20) == (cycle < 37)
    await read_context(dut, 1, reference(image, weights, 2))
    await read_context(dut, 0, first)
    await edge(dut, reset=True)
    await edge(dut)
    await read_context(dut, 0, [0, 0, 0, 0])

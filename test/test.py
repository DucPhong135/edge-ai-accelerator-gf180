import random

import cocotb
from cocotb.triggers import ReadOnly, Timer

from ternary_reference import next_sum, signed_result


class Pins:
    def __init__(self, dut):
        self.dut = dut

    def drive(self, activation=0, weight=0, *, reset_n=True, enable=True,
              clear=False, valid=False, high_byte=False, unused=0):
        self.dut.rst_n.value = int(reset_n)
        self.dut.ena.value = int(enable)
        self.dut.ui_in.value = activation & 0xff
        self.dut.uio_in.value = (
            weight | (int(valid) << 2) | (int(clear) << 3)
            | (int(high_byte) << 4) | (unused << 5)
        )

    def check_byte(self, expected, context):
        assert int(self.dut.uo_out.value) == expected, (
            f"{context}: expected 0x{expected:02x}, got {self.dut.uo_out.value}"
        )
        assert int(self.dut.uio_out.value) == 0, context
        assert int(self.dut.uio_oe.value) == 0, context

    async def edge(self, activation=0, weight=0, *, expected_byte=None, **controls):
        self.dut.clk.value = 0
        self.drive(activation, weight, **controls)
        await Timer(50, unit="ns")
        self.dut.clk.value = 1
        await Timer(40, unit="ns")
        await ReadOnly()
        if expected_byte is not None:
            self.check_byte(expected_byte, f"rising edge, activation={activation}, weight={weight}")
        # Leave ReadOnly before changing the clock or the pins.
        await Timer(10, unit="ns")

    async def check_sum(self, expected, *, enable=True, context="accumulator"):
        # Clock stays fixed during both reads. The next edge supplies its own
        # setup interval before raising the clock.
        for high_byte in (False, True):
            self.drive(enable=enable, high_byte=high_byte)
            await Timer(40, unit="ns")
            await ReadOnly()
            selected_byte = (expected >> (8 * high_byte)) & 0xff
            self.check_byte(selected_byte, f"{context}, high byte={high_byte}")
            await Timer(1, unit="ns")

    async def check_without_edge(self, expected, **controls):
        self.drive(**controls)
        await Timer(40, unit="ns")
        await ReadOnly()
        self.check_byte(expected, "input transition without a rising edge")
        await Timer(1, unit="ns")

    async def reset(self):
        await self.edge(reset_n=False)
        await self.check_sum(0)


@cocotb.test()
async def reset_priority_and_edge_timing(dut):
    """V01, V13. Observe both synchronous state and asynchronous byte selection."""
    pins = Pins(dut)
    await pins.reset()
    await pins.edge(-128, 1, valid=True, expected_byte=0x80)
    await pins.check_sum(0xff80)

    await pins.check_without_edge(0xff, reset_n=False, enable=False, clear=True,
                                  valid=True, activation=127, weight=1, high_byte=True)
    await pins.edge(127, 1, reset_n=False, enable=False, clear=True, valid=True,
                    expected_byte=0)
    await pins.check_sum(0, enable=False)
    await pins.edge(17, 1, valid=True, expected_byte=17)
    await pins.check_without_edge(17, activation=-128, weight=2, valid=True, clear=True)
    await pins.check_without_edge(17, activation=127, weight=2, unused=7)
    await pins.edge(-128, 2, valid=False, expected_byte=17)
    await pins.check_sum(17)


@cocotb.test()
async def exhaustive_single_terms(dut):
    """V02. Exercise every signed input with each of the three legal encodings."""
    pins = Pins(dut)
    await pins.reset()
    for activation in range(-128, 128):
        for code, weight in enumerate((0, 1, -1)):
            await pins.edge(clear=True)
            await pins.edge(activation, code, valid=True)
            await pins.check_sum((activation * weight) % 65536,
                                 context=f"activation={activation}, code={code}")


@cocotb.test()
async def reserved_weight_holds(dut):
    """V03. Apply every activation with the reserved encoding to a nonzero sum."""
    pins = Pins(dut)
    await pins.reset()
    await pins.edge(-37, 1, valid=True)
    for activation in range(-128, 128):
        await pins.edge(activation, 3, valid=True)
        await pins.check_sum(0xffdb, context=f"reserved weight, activation={activation}")


@cocotb.test()
async def signed_extremes_and_byte_selection(dut):
    """V04, V08. Check explicit signed results through the output byte mux."""
    pins = Pins(dut)
    await pins.reset()
    for activation, code, expected in (
        (-128, 2, 0x0080), (-128, 1, 0xff80), (127, 1, 0x007f),
        (127, 2, 0xff81), (-1, 1, 0xffff), (0, 1, 0), (0, 2, 0),
        (-128, 0, 0),
    ):
        await pins.edge(clear=True)
        await pins.edge(activation, code, valid=True)
        await pins.check_sum(expected)
        await pins.check_sum(expected, enable=False)


@cocotb.test()
async def continuous_stream_and_independent_vectors(dut):
    """V05, V11. Stream consecutive edges and clear between vectors."""
    pins = Pins(dut)
    await pins.reset()
    for vector, final_result in (
        (((12, 1, 12), (-5, 2, 17), (-128, 2, 145), (127, 0, 145)), 0x0091),
        (((-128, 1, -128), (127, 2, -255), (-1, 1, -256), (1, 2, -257)), 0xfeff),
        (((2, 1, 2), (10, 1, 12), (8, 1, 20), (5, 1, 25)), 25),
    ):
        await pins.edge(clear=True)
        for activation, code, intermediate in vector:
            await pins.edge(activation, code, valid=True, expected_byte=intermediate & 0xff)
        await pins.check_sum(final_result)


@cocotb.test()
async def hold_clear_and_resume(dut):
    """V06, V07. Exercise each priority branch starting from a nonzero sum."""
    pins = Pins(dut)
    await pins.reset()
    await pins.edge(-128, 1, valid=True)
    await pins.edge(127, 1, valid=False, expected_byte=0x80)
    await pins.edge(-128, 2, enable=False, valid=True, expected_byte=0x80)
    await pins.edge(127, 2, enable=False, clear=True, valid=True, expected_byte=0x80)
    await pins.check_sum(0xff80, enable=False)
    await pins.edge(1, 1, valid=True)
    await pins.check_sum(0xff81)
    await pins.edge(-128, 2, clear=True, valid=True, expected_byte=0)
    await pins.check_sum(0)
    await pins.edge(5, 1, valid=True, expected_byte=5)
    await pins.check_sum(5)


@cocotb.test()
async def exact_limit_and_modular_wrap(dut):
    """V09, V12. Cover the 255-term exact bound and wrap in each direction."""
    pins = Pins(dut)
    await pins.reset()
    for code, exact, length, wrapped in ((2, 32640, 256, 0x8000), (1, -32640, 257, 0x7f80)):
        await pins.edge(clear=True)
        for _ in range(255):
            await pins.edge(-128, code, valid=True)
        await pins.check_sum(exact % 65536, context=f"255 terms, signed result {exact}")
        for _ in range(255, length):
            await pins.edge(-128, code, valid=True)
        await pins.check_sum(wrapped, context=f"{length} terms, wrapped result {signed_result(wrapped)}")


@cocotb.test()
async def seeded_random_protocol_steps(dut):
    """V10. Compare both bytes after each of 10,000 independently modeled edges."""
    pins = Pins(dut)
    for seed in (42, 180, 2026, 20261211):
        generator = random.Random(seed)
        await pins.reset()
        expected = 0
        for step in range(2500):
            activation = generator.randrange(-128, 128)
            weight = generator.randrange(4)
            controls = {
                "reset_n": generator.random() >= 0.02,
                "enable": generator.random() >= 0.12,
                "clear": generator.random() < 0.03,
                "valid": generator.random() < 0.8,
            }
            expected = next_sum(expected, activation, weight, **controls)
            high_byte = bool(generator.getrandbits(1))
            await pins.edge(activation, weight, high_byte=high_byte,
                            unused=generator.randrange(8), **controls)
            await pins.check_sum(expected, enable=controls["enable"],
                                 context=f"seed={seed}, step={step}")
        dut._log.info("Seed %d: 2500 steps checked", seed)

# SPDX-License-Identifier: Apache-2.0

from dataclasses import dataclass

from cocotb.triggers import Timer
from cocotb.types import LogicArray


CLEAR = 0b000
LOAD_ACT = 0b001
LOAD_WEIGHT = 0b010
COMPUTE = 0b011
READ_RESULT = 0b100


@dataclass(frozen=True)
class PinSample:
    uio_out: LogicArray
    uio_oe: LogicArray
    uo_out: LogicArray

    @property
    def ready(self):
        return int(self.uio_out[4])

    @property
    def busy(self):
        return int(self.uio_out[5])

    @property
    def result_valid(self):
        return int(self.uio_out[6])

    @property
    def result_data(self):
        return int(self.uo_out)


class HostDriver:
    def __init__(self, dut):
        self.dut = dut
        self.dut.clk.value = 0
        self.dut.rst_n.value = 0
        self.dut.ena.value = 1
        self.dut.ui_in.value = 0
        self.dut.uio_in.value = 0

    def sample(self):
        return PinSample(self.dut.uio_out.value, self.dut.uio_oe.value, self.dut.uo_out.value)

    async def step(self, opcode=None, data=0, *, ena=None, rst_n=None, reserved=0, valid=True):
        # Set up the pins with the clock low and sample ready before acceptance.
        self.dut.clk.value = 0
        if ena is not None:
            self.dut.ena.value = ena
        if rst_n is not None:
            self.dut.rst_n.value = rst_n
        self.dut.ui_in.value = data & 0xFF
        # A test can leave an opcode on the pins while withholding command valid.
        command_bits = 0 if opcode is None else opcode | (0x08 if valid else 0)
        self.dut.uio_in.value = command_bits | (reserved << 7)
        await Timer(5, unit="us")
        before = self.sample()
        self.dut.clk.value = 1
        # Let the response settle before sampling. The long period supports
        # functional gate-level simulation as well as RTL simulation.
        await Timer(5, unit="us")
        return before, self.sample()

    async def command(self, opcode, data=0, *, reserved=0, timeout_cycles=64):
        # Hold the request through any busy edges and return its post-edge result.
        for _ in range(timeout_cycles):
            before, after = await self.step(opcode, data, reserved=reserved)
            if before.ready:
                return after
        raise AssertionError(f"opcode {opcode:03b} not accepted within {timeout_cycles} cycles")

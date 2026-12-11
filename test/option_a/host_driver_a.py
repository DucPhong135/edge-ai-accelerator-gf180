# SPDX-License-Identifier: Apache-2.0
import json
from pathlib import Path

from cocotb.triggers import Timer

CLEAR, LOAD_ACT, LOAD_WEIGHT, COMPUTE, READ_RESULT, RESERVED5, REPLACE_WEIGHT, RESERVED7 = range(8)
OBSERVATIONS = (
    "issue", "accumulate", "clear_acc", "act0", "act1", "weight0", "weight1",
    "act_write_en", "weight_write_en", "act_write_bank", "act_write_offset",
    "compute_context", "active_base", "act_count", "refill_count", "weight_count", "rotation",
)


class HostA:
    def __init__(self, dut, name):
        # Each scenario retains one edge record per clock, including rejected
        # commands. These observations diagnose ownership, never generate sums.
        self.dut = dut
        self.trace = Path("sim_build/option_a") / f"trace-{name}.jsonl"
        self.trace.parent.mkdir(parents=True, exist_ok=True)
        self.trace.write_text("", encoding="utf-8")
        self.edge = 0
        for signal, value in (("clk", 0), ("rst_n", 0), ("ena", 1), ("ui_in", 0), ("uio_in", 0)):
            getattr(dut, signal).value = value

    def sample(self):
        # Payload can be unknown until logically full; control and pin assertions
        # only demand known data when the protocol makes that value meaningful.
        def integer(handle):
            return int(handle.value) if handle.value.is_resolvable else None
        flags = integer(self.dut.uio_out)
        result = {"ready": None if flags is None else (flags >> 4) & 1,
                  "busy": None if flags is None else (flags >> 5) & 1,
                  "result_valid": None if flags is None else (flags >> 6) & 1,
                  "result_data": integer(self.dut.uo_out), "oe": integer(self.dut.uio_oe)}
        result.update({name: integer(getattr(self.dut.dut, name)) for name in OBSERVATIONS})
        return result

    async def step(self, opcode=None, data=0, *, valid=True, ena=None, rst_n=None):
        # Drive with clock low, then let opcode-dependent ready settle before
        # the accepting edge. Sample responses after sequential updates settle.
        self.dut.clk.value = 0
        if ena is not None:
            self.dut.ena.value = ena
        if rst_n is not None:
            self.dut.rst_n.value = rst_n
        self.dut.ui_in.value = data & 255
        self.dut.uio_in.value = 0 if opcode is None else opcode | (8 if valid else 0)
        await Timer(20, unit="ns")
        before = self.sample()
        self.dut.clk.value = 1
        await Timer(20, unit="ns")
        after = self.sample()
        # Acceptance and transfer destinations use pre-edge signals. Post-edge
        # counters already include this transfer and must not label its address.
        accepted = bool(opcode is not None and valid and before["ready"])
        active = [] if before["active_base"] is None else [(before["active_base"] + x) % 6 for x in range(4)]
        destination = None
        if before["act_write_en"]:
            destination = ["activation", before["act_write_bank"], before["act_write_offset"]]
        if before["weight_write_en"]:
            assert destination is None, "two external operand transfers on one edge"
            destination = ["weight", before["weight_count"]]
        # Physical bank checks are separate from the tensor-derived oracle.
        # Concurrent issue/write must use a free bank and only one bus transfer.
        if before["busy"] and before["act_write_en"]:
            assert before["act_write_bank"] not in active, "write into an active bank"
        assert after["oe"] == 0x70
        with self.trace.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps({"edge": self.edge, "opcode": opcode, "data": data & 255,
                                     "valid": valid, "accepted": accepted, "destination": destination,
                                     "active_banks": active, "free_banks": [x for x in range(6) if x not in active],
                                     "before": before, "after": after}) + "\n")
        self.edge += 1
        return before, after

    async def reset(self):
        # Reset is synchronous: clock it once before testing known idle state.
        _, after = await self.step(rst_n=0, ena=1)
        assert not after["busy"] and not after["result_valid"]
        _, after = await self.step(rst_n=1)
        assert after["ready"] and not after["busy"]

    async def idle(self, opcode=None, data=0, **kwargs):
        # Idle malformed commands handshake as no-ops rather than backpressure.
        before, after = await self.step(opcode, data, **kwargs)
        assert before["ready"] == 1 and before["busy"] == 0
        assert after["busy"] == 0
        return after

    async def load(self, opcode, values):
        for value in values:
            await self.idle(opcode, value)

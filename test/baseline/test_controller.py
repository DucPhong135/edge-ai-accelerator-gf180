# SPDX-License-Identifier: Apache-2.0

from random import Random

import cocotb
from cocotb.triggers import ReadOnly, Timer


CLEAR = 0b000
LOAD_ACT = 0b001
LOAD_WEIGHT = 0b010
COMPUTE = 0b011
READ_RESULT = 0b100
RESERVED = (0b101, 0b110, 0b111)
ZERO_SUMS = (0, 0, 0, 0)


def make_tile(seed):
    random = Random(seed)
    activations = [
        [[random.randrange(-128, 128) for _ in range(4)] for _ in range(4)]
        for _ in range(3)
    ]
    weights = [
        [
            [[random.randrange(-128, 128) for _ in range(2)] for _ in range(4)]
            for _ in range(3)
        ]
        for _ in range(3)
    ]
    activations[2][2][3] = -128
    activations[2][3][3] = 127
    weights[2][2][3] = [127, -128]
    return activations, weights


def reference_products(activations, weights):
    # Traverse the tensor dimensions directly to predict every committed product.
    return [
        tuple(
            activations[ky][position + kx][ci] * channel_pair[output_channel]
            for position in range(2)
            for output_channel in range(2)
        )
        for ky, row in enumerate(weights)
        for kx, pixel in enumerate(row)
        for ci, channel_pair in enumerate(pixel)
    ]


def operand_bytes(activations, weights):
    activation_bytes = [value for row in activations for pixel in row for value in pixel]
    weight_bytes = [
        value for row in weights for pixel in row for channel_pair in pixel for value in channel_pair
    ]
    return activation_bytes, weight_bytes


def counts(dut):
    return tuple(
        int(getattr(dut.control, name).value)
        for name in ("act_count", "weight_count", "read_count")
    )


def sums(dut):
    return tuple(
        getattr(dut, name).value.to_signed() for name in ("acc00", "acc01", "acc10", "acc11")
    )


def check_signals(dut, expected, stage):
    for name, value in expected.items():
        actual = int(getattr(dut, name).value)
        assert actual == value, f"{stage}: {name} expected {value}, got {actual}"


async def edge(dut, opcode=None, data=0, *, valid=True, reset=False, before=None, after=None):
    # Set up the command on the low clock so pre-edge checks see settled strobes.
    dut.clk.value = 0
    dut.reset.value = int(reset)
    dut.cmd_opcode.value = opcode if opcode is not None else 0
    dut.cmd_valid.value = int(opcode is not None and valid)
    dut.write_data.value = data & 0xFF
    await Timer(5, unit="ns")
    if before is not None:
        check_signals(dut, before, "before rising edge")

    dut.clk.value = 1
    # Sample the registers only after the update. The timer below returns to
    # a writable phase before the next command or reset can be driven.
    await ReadOnly()
    check_signals(dut, {"result_valid": 0, **(after or {})}, "after rising edge")
    await Timer(5, unit="ns")


async def reset_controller(dut):
    await edge(
        dut, LOAD_ACT, 91, reset=True,
        before={
            "cmd_ready": 0, "busy": 0, "issue": 0, "accumulate": 0, "clear_acc": 1,
            "act_write_en": 0, "weight_write_en": 0,
        },
        after={"result_data": 0},
    )
    assert counts(dut) == (0, 0, 0)
    assert sums(dut) == ZERO_SUMS
    await edge(
        dut,
        after={"cmd_ready": 1, "busy": 0, "issue": 0, "accumulate": 0},
    )
    assert counts(dut) == (0, 0, 0)
    assert sums(dut) == ZERO_SUMS


async def load_bytes(dut, opcode, values, *, start_address=0):
    is_activation = opcode == LOAD_ACT
    for address, value in enumerate(values, start=start_address):
        await edge(
            dut, opcode, value,
            before={
                "cmd_ready": 1,
                "act_write_en": int(is_activation),
                "weight_write_en": int(not is_activation),
                "act_write_addr" if is_activation else "weight_write_addr": address,
            },
        )


async def start_compute(dut):
    await edge(
        dut, COMPUTE,
        before={"cmd_ready": 1, "busy": 0, "issue": 0, "accumulate": 0},
        after={"cmd_ready": 0, "busy": 1, "issue": 1, "accumulate": 0},
    )


async def run_compute(dut, tile, initial_sums=ZERO_SUMS, *, next_activation=None):
    products = reference_products(*tile)
    expected_sums = initial_sums
    assert sums(dut) == expected_sums
    await start_compute(dut)
    assert sums(dut) == expected_sums

    busy_requests = (CLEAR, LOAD_ACT, LOAD_WEIGHT, COMPUTE, READ_RESULT, *RESERVED)
    # Exercise every issue and commit edge while presenting commands the controller
    # must ignore. The held load at E37 can be accepted on the next edge.
    for cycle in range(1, 38):
        draining = cycle == 37
        opcode = LOAD_ACT if draining else busy_requests[(cycle - 1) % len(busy_requests)]
        await edge(
            dut, opcode, 0xA5 if next_activation is None else next_activation,
            before={
                "cmd_ready": 0, "busy": 1,
                "issue": int(not draining), "accumulate": int(cycle > 1), "clear_acc": 0,
                "act_write_en": 0, "weight_write_en": 0,
            },
            after={"cmd_ready": int(draining), "busy": int(not draining)},
        )
        if cycle > 1:
            expected_sums = tuple(
                total + product for total, product in zip(expected_sums, products[cycle - 2])
            )
        assert sums(dut) == expected_sums, f"incorrect committed products after E{cycle}"
        assert counts(dut)[:2] == ((0, 0) if draining else (48, 72))
    assert counts(dut)[2] == 0
    if next_activation is not None:
        await edge(
            dut, LOAD_ACT, next_activation,
            before={"cmd_ready": 1, "busy": 0, "act_write_en": 1, "act_write_addr": 0},
        )
        assert counts(dut) == (1, 0, 0)
    return expected_sums


async def read_all(dut, expected_sums, *, gap=False):
    # Serialize signed Python sums as four little-endian bytes per lane.
    expected_bytes = b"".join(total.to_bytes(4, "little", signed=True) for total in expected_sums)
    for index, expected_byte in enumerate(expected_bytes):
        if gap and index == 6:
            await edge(dut, READ_RESULT, valid=False, after={"result_data": expected_bytes[5]})
            assert counts(dut)[2] == index
        await edge(
            dut, READ_RESULT, before={"cmd_ready": 1},
            after={"result_valid": 1, "result_data": expected_byte},
        )
        assert counts(dut)[2] == index + 1
    await edge(dut, READ_RESULT, before={"cmd_ready": 1}, after={"result_data": expected_bytes[-1]})
    assert counts(dut)[2] == 16


@cocotb.test()
async def dense_protocol_limits_and_issue_timing(dut):
    await reset_controller(dut)
    tile = make_tile(18)
    activations, weights = operand_bytes(*tile)
    await edge(dut, LOAD_ACT, 61, valid=False, before={"act_write_en": 0})
    await edge(dut, LOAD_WEIGHT, 71, valid=False, before={"weight_write_en": 0})
    assert counts(dut) == (0, 0, 0)

    await load_bytes(dut, LOAD_ACT, activations)
    await edge(dut, LOAD_ACT, 0xE1, before={"cmd_ready": 1, "act_write_en": 0})
    await edge(dut, COMPUTE, after={"cmd_ready": 1, "busy": 0})
    assert counts(dut) == (48, 0, 0)
    await load_bytes(dut, LOAD_WEIGHT, weights[:-1])
    await edge(dut, COMPUTE, after={"cmd_ready": 1, "busy": 0, "issue": 0})
    assert counts(dut) == (48, 71, 0)
    await load_bytes(dut, LOAD_WEIGHT, weights[-1:], start_address=71)
    await edge(dut, LOAD_WEIGHT, 0xDA, before={"cmd_ready": 1, "weight_write_en": 0})
    await edge(dut, COMPUTE, valid=False, after={"cmd_ready": 1, "busy": 0})
    assert counts(dut) == (48, 72, 0)
    for opcode in RESERVED:
        await edge(
            dut, opcode, 7,
            before={"cmd_ready": 1, "act_write_en": 0, "weight_write_en": 0, "clear_acc": 0},
            after={"cmd_ready": 1, "busy": 0},
        )
        assert counts(dut) == (48, 72, 0)
        assert sums(dut) == ZERO_SUMS

    expected_sums = await run_compute(dut, tile, next_activation=-111)
    await read_all(dut, expected_sums, gap=True)


@cocotb.test()
async def consecutive_chunks_retain_sums_and_restart_readout(dut):
    await reset_controller(dut)
    first_tile = make_tile(37)
    first_activations, first_weights = operand_bytes(*first_tile)
    await load_bytes(dut, LOAD_WEIGHT, first_weights)
    await edge(dut, COMPUTE, after={"cmd_ready": 1, "busy": 0})
    assert counts(dut) == (0, 72, 0)
    await load_bytes(dut, LOAD_ACT, first_activations[:-1])
    await edge(dut, COMPUTE, after={"cmd_ready": 1, "busy": 0, "issue": 0})
    assert counts(dut) == (47, 72, 0)
    await load_bytes(dut, LOAD_ACT, first_activations[-1:], start_address=47)
    first_sums = await run_compute(dut, first_tile)
    await read_all(dut, first_sums)

    second_tile = make_tile(104)
    second_activations, second_weights = operand_bytes(*second_tile)
    await load_bytes(dut, LOAD_ACT, second_activations)
    await load_bytes(dut, LOAD_WEIGHT, second_weights)
    assert counts(dut) == (48, 72, 16)
    combined_sums = await run_compute(dut, second_tile, first_sums)
    await read_all(dut, combined_sums)

    await edge(dut, LOAD_ACT, 2)
    await edge(dut, LOAD_WEIGHT, 3)
    await edge(dut, CLEAR, valid=False, before={"clear_acc": 0})
    assert counts(dut) == (1, 1, 16)
    assert sums(dut) == combined_sums
    await edge(dut, CLEAR, before={"clear_acc": 1})
    assert counts(dut) == (0, 0, 0)
    assert sums(dut) == ZERO_SUMS
    await read_all(dut, ZERO_SUMS)


@cocotb.test()
async def reset_aborts_compute_and_drain(dut):
    await reset_controller(dut)
    abandoned_tile = make_tile(72)
    abandoned_activations, abandoned_weights = operand_bytes(*abandoned_tile)
    for issued in (6, 36):
        await load_bytes(dut, LOAD_ACT, abandoned_activations)
        await load_bytes(dut, LOAD_WEIGHT, abandoned_weights)
        await start_compute(dut)
        for cycle in range(1, issued + 1):
            await edge(dut, before={"issue": 1, "accumulate": int(cycle > 1)})
        check_signals(
            dut, {"cmd_ready": 0, "busy": 1, "issue": int(issued < 36), "accumulate": 1},
            "pending product before reset",
        )
        assert sums(dut) != ZERO_SUMS
        await reset_controller(dut)

        recovery_tile = make_tile(200 + issued)
        recovery_activations, recovery_weights = operand_bytes(*recovery_tile)
        await load_bytes(dut, LOAD_ACT, recovery_activations)
        await load_bytes(dut, LOAD_WEIGHT, recovery_weights)
        expected_sums = await run_compute(dut, recovery_tile)
        await read_all(dut, expected_sums)
        await edge(dut, CLEAR)

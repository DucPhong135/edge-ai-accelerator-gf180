# SPDX-License-Identifier: Apache-2.0

import json
import os
from pathlib import Path
from random import Random
from typing import NamedTuple

import cocotb

from golden_model import convolution_group
from host_driver import CLEAR, COMPUTE, LOAD_ACT, LOAD_WEIGHT, READ_RESULT, HostDriver


class Group(NamedTuple):
    activations: list
    weights: list
    output_y: int
    output_x: int
    output_channel: int
    activation_zero_point: int


def packed_chunks(group):
    # Pack the host payload in buffer order, padding the window and final channels.
    image, kernel, y, x, output_channel, zero_point = group
    channels = len(image[0][0])
    output_channels = len(kernel[0][0][0])
    for channel_base in range(0, channels, 4):
        activations = []
        for row in range(y - 1, y + 2):
            for column in range(x - 1, x + 3):
                inside = 0 <= row < len(image) and 0 <= column < len(image[0])
                for channel in range(channel_base, channel_base + 4):
                    activations.append(image[row][column][channel] if inside and channel < channels else zero_point)

        weights = []
        for kernel_row in kernel:
            for pixel_weights in kernel_row:
                for channel in range(channel_base, channel_base + 4):
                    for output in range(output_channel, output_channel + 2):
                        in_range = channel < channels and output < output_channels
                        weights.append(pixel_weights[channel][output] if in_range else 0)
        yield activations, weights


def result_bytes(values):
    return b"".join(value.to_bytes(4, "little", signed=True) for value in values)


def assert_pins(sample, ready, busy, result_valid, where):
    actual = sample.ready, sample.busy, sample.result_valid
    expected = ready, busy, result_valid
    assert actual == expected, f"{where}: expected ready/busy/result_valid {expected}, got {actual}"


async def reset(host):
    _, after = await host.step(rst_n=0, ena=1)
    assert_pins(after, 0, 0, 0, "reset")
    _, after = await host.step(rst_n=1)
    assert_pins(after, 1, 0, 0, "reset released")


async def idle_command(host, opcode=None, data=0, *, where=None, valid=True):
    where = where or f"opcode {opcode}"
    before, after = await host.step(opcode, data, valid=valid)
    assert (before.ready, before.busy) == (1, 0), f"{where}: controller was not idle"
    assert_pins(after, 1, 0, 0, where)


async def load_tile(host, opcode, values):
    for index, value in enumerate(values):
        await idle_command(host, opcode, value, where=f"opcode {opcode:03b} load byte {index}")


async def start_compute(host):
    before, after = await host.step(COMPUTE)
    assert (before.ready, before.busy) == (1, 0), "E0: COMPUTE not accepted"
    assert_pins(after, 0, 1, 0, "after E0")


async def compute(host, *, probe_busy=False):
    await start_compute(host)
    busy_commands = (CLEAR, LOAD_ACT, LOAD_WEIGHT, COMPUTE, READ_RESULT, 0b101, 0b110, 0b111)
    # E37 is still busy before the edge. The next request can handshake at E38.
    for edge in range(1, 38):
        opcode = busy_commands[(edge - 1) % len(busy_commands)] if probe_busy else None
        if probe_busy and edge == 37:
            opcode = READ_RESULT
        before, after = await host.step(opcode, 0xEE)
        assert_pins(before, 0, 1, 0, f"before E{edge}")
        done = edge == 37
        assert_pins(after, int(done), int(not done), 0, f"after E{edge}")


async def read_and_compare(host, expected_values, observed, *, gap=False):
    # Compare the wire byte on every accepted read before rebuilding the signed lanes.
    expected_bytes = result_bytes(expected_values)
    for index, expected in enumerate(expected_bytes):
        if gap and index == 5:
            await idle_command(host, READ_RESULT, valid=False, where="read gap without valid")
        before, after = await host.step(READ_RESULT)
        actual = after.result_data
        observed.append(actual)
        assert (before.ready, before.busy) == (1, 0), f"result byte {index}: read not accepted"
        assert_pins(after, 1, 0, 1, f"result byte {index}")
        assert actual == expected, f"result byte {index}: expected {expected:02x}, got {actual:02x}"
    raw = bytes(observed)
    actual_values = tuple(int.from_bytes(raw[index:index + 4], "little", signed=True) for index in range(0, 16, 4))
    assert actual_values == expected_values, f"signed sums: expected {expected_values}, got {actual_values}"
    await idle_command(host, READ_RESULT, where="read 17 must be rejected")


async def run_group(host, group, *, expected=None, clear=True, observed=None):
    if clear:
        await idle_command(host, CLEAR)
    for activations, weights in packed_chunks(group):
        await load_tile(host, LOAD_ACT, activations)
        await load_tile(host, LOAD_WEIGHT, weights)
        await compute(host)
    if expected is None:
        expected = convolution_group(*group)
    await read_and_compare(host, expected, [] if observed is None else observed)


def random_group(seed, case_index, *, channels=None):
    # Seed each group independently so replay can jump straight to its index.
    rng = Random(f"{seed}/{case_index}")
    height = rng.randrange(1, 5)
    width = rng.randrange(1, 8)
    if channels is None:
        channels = rng.choice((1, 2, 3, 4, 5, 7, 8, 9, 12, 15, 16, 17, 32, 64))
    outputs = rng.randrange(1, 6)
    activations = [
        [[rng.randrange(-128, 128) for _ in range(channels)] for _ in range(width)]
        for _ in range(height)
    ]
    weights = [
        [[[rng.randrange(-128, 128) for _ in range(outputs)] for _ in range(channels)]
         for _ in range(3)]
        for _ in range(3)
    ]
    return Group(
        activations, weights, rng.randrange(height), 2 * rng.randrange((width + 1) // 2),
        2 * rng.randrange((outputs + 1) // 2), rng.randrange(-128, 128),
    )


def constant_group(activation, weight_pair):
    activations = [[[activation] * 4 for _ in range(4)] for _ in range(3)]
    weights = [[[list(weight_pair) for _ in range(4)] for _ in range(3)] for _ in range(3)]
    return Group(activations, weights, 1, 1, 0, 0)


@cocotb.test()
async def signed_arithmetic_and_kernel_impulses(dut):
    host = HostDriver(dut)
    await reset(host)
    extrema = constant_group(-128, (-128, 127))
    await run_group(host, extrema, expected=(589824, -585216, 589824, -585216))

    cancellation = constant_group(127, (0, 0))
    cancellation.weights[0][0][0] = [-128, 127]
    cancellation.weights[2][2][3] = [127, -128]
    cancellation.weights[1][1][1] = [1, 1]
    await run_group(host, cancellation, expected=(0, 0, 0, 0))

    for kernel_y in range(3):
        for kernel_x in range(3):
            for channel in range(4):
                impulse = constant_group(0, (0, 0))
                impulse.activations[kernel_y][kernel_x][channel] = -7
                impulse.activations[kernel_y][kernel_x + 1][channel] = 11
                impulse.weights[kernel_y][kernel_x][channel] = [-13, 17]
                await run_group(host, impulse, expected=(91, -119, -143, 187))


@cocotb.test()
async def chunk_retention_padding_and_tails(dut):
    host = HostDriver(dut)
    await reset(host)
    sixteen_chunks = random_group(6432, 0, channels=64)
    await run_group(host, sixteen_chunks)

    image = [[[11, -7, 5, -3, 2], [-19, 13, -17, 23, -29], [31, -37, 41, 43, -47]]]
    weights = [[[[ky * 21 - kx * 13 + ci * 3] for ci in range(5)]
                for kx in range(3)] for ky in range(3)]
    await run_group(host, Group(image, weights, 0, 0, 0, -19))
    await run_group(host, Group(image, weights, 0, 2, 0, -19))


@cocotb.test()
async def dense_command_limits_and_busy_edges(dut):
    host = HostDriver(dut)
    await reset(host)
    group = constant_group(-128, (-128, 127))
    expected = convolution_group(*group)
    activations, weights = next(packed_chunks(group))

    for short_opcode in (LOAD_ACT, LOAD_WEIGHT):
        await idle_command(host, CLEAR)
        await idle_command(host, LOAD_ACT, 0xFF, valid=False, where="activation load without valid")
        await idle_command(host, LOAD_WEIGHT, 0xFF, valid=False, where="weight load without valid")
        await load_tile(host, LOAD_ACT, activations[:-1] if short_opcode == LOAD_ACT else activations)
        await load_tile(host, LOAD_WEIGHT, weights[:-1] if short_opcode == LOAD_WEIGHT else weights)
        await idle_command(host, COMPUTE, where=f"one byte short for opcode {short_opcode}")
        await idle_command(host, short_opcode, activations[-1] if short_opcode == LOAD_ACT else weights[-1])
        await idle_command(host, LOAD_ACT, 127, where="full activation buffer")
        await idle_command(host, LOAD_WEIGHT, 42, where="full weight buffer")
        for reserved in (0b101, 0b110, 0b111):
            await idle_command(host, reserved, 36, where=f"dense reserved opcode {reserved:03b}")
        await compute(host, probe_busy=True)
        await read_and_compare(host, expected, [], gap=True)


@cocotb.test()
async def resets_during_issue_and_final_drain(dut):
    host = HostDriver(dut)
    await reset(host)
    abandoned = constant_group(-128, (-128, 127))
    clean = constant_group(5, (-3, 7))
    activations, weights = next(packed_chunks(abandoned))
    for reset_edge in (18, 37):
        # Drive reset before the selected edge so issue or drain is interrupted.
        await idle_command(host, CLEAR)
        await load_tile(host, LOAD_ACT, activations)
        await load_tile(host, LOAD_WEIGHT, weights)
        _, first_byte = await host.step(READ_RESULT)
        assert first_byte.result_valid == 1, "pre-reset result cursor was not advanced"
        await start_compute(host)
        for edge in range(1, reset_edge):
            _, after = await host.step()
            assert_pins(after, 0, 1, 0, f"before reset on E{reset_edge}: after E{edge}")
        await reset(host)
        await read_and_compare(host, (0, 0, 0, 0), [])
        await idle_command(host, COMPUTE, where="reset must clear both operand counts")
        await run_group(host, clean, clear=False)


@cocotb.test()
async def seeded_convolution(dut):
    host = HostDriver(dut)
    seed = int(os.environ.get("DENSE_SEED", "60824"), 0)
    count = int(os.environ.get("DENSE_CASES", "1000"))
    replay = os.environ.get("DENSE_CASE_INDEX")
    if count < 1 or (replay is not None and int(replay) < 0):
        raise ValueError("DENSE_CASES must be positive and DENSE_CASE_INDEX must be nonnegative")
    cases = range(count) if replay is None else (int(replay),)
    if replay is not None:
        dut._log.info("Replaying dense case %d with master seed %d", cases[0], seed)
    await reset(host)
    completed = 0
    for index in cases:
        group = random_group(seed, index)
        expected = convolution_group(*group)
        observed = []
        try:
            await run_group(host, group, expected=expected, observed=observed)
        except Exception as error:
            artifact = Path("sim_build/dense") / f"failure-{seed}-{index}.json"
            artifact.parent.mkdir(parents=True, exist_ok=True)
            replay_command = (
                f"DENSE_SEED={seed} DENSE_CASE_INDEX={index} "
                "COCOTB_TEST_FILTER=seeded_convolution make -B dense WAVES=1 "
                "COCOTB_RESULTS_FILE=sim_build/dense/replay.xml"
            )
            artifact.write_text(json.dumps({
                "seed": seed,
                "case_index": index,
                "completed": completed,
                "group": group._asdict(),
                "expected_signed": expected,
                "expected_bytes": list(result_bytes(expected)),
                "observed_bytes": observed,
                "error": str(error),
                "replay_command": replay_command,
            }, indent=2) + "\n", encoding="utf-8")
            raise AssertionError(f"Dense case {index} failed. Evidence: {artifact}. Replay: {replay_command}") from error
        completed += 1
        if completed % 100 == 0:
            dut._log.info("Dense random comparisons completed: %d/%d", completed, len(cases))
    dut._log.info("Dense random comparison count: %d, master seed: %d", completed, seed)

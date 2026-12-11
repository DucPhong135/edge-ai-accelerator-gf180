# SPDX-FileCopyrightText: © 2024 Tiny Tapeout
# SPDX-License-Identifier: Apache-2.0

import cocotb

from host_driver import CLEAR, COMPUTE, LOAD_ACT, LOAD_WEIGHT, READ_RESULT, HostDriver


EXPECTED_RESULT = bytes.fromhex("15 40 00 00 5f c0 ff ff 5d c0 ff ff 38 3f 00 00")


def check_directions(sample):
    assert int(sample.uio_oe) == 0x70
    assert int(sample.uio_out) & 0x8F == 0


def check_status(sample, *, ready, busy, result_valid):
    check_directions(sample)
    assert (sample.ready, sample.busy, sample.result_valid) == (ready, busy, result_valid)


def check_result(sample, expected_byte):
    assert sample.result_valid == 1
    assert sample.result_data == expected_byte


async def reset_enabled(host):
    _, after = await host.step(rst_n=0, ena=1)
    check_status(after, ready=0, busy=0, result_valid=0)
    assert after.result_data == 0
    _, after = await host.step(rst_n=1)
    check_status(after, ready=1, busy=0, result_valid=0)


async def load_known_answer_tile(host):
    # Tag only the first and last products so the final byte check detects a lost drain.
    activations = [[[0] * 4 for _ in range(4)] for _ in range(3)]
    activations[0][0][0] = 3
    activations[0][1][0] = -5
    activations[2][2][3] = -128
    activations[2][3][3] = 127

    weights = [[[[0] * 2 for _ in range(4)] for _ in range(3)] for _ in range(3)]
    weights[0][0][0] = [7, -11]
    weights[2][2][3] = [-128, 127]

    for row in activations:
        for column in row:
            for value in column:
                sample = await host.command(LOAD_ACT, value, reserved=1)
                check_status(sample, ready=1, busy=0, result_valid=0)
    for row in weights:
        for column in row:
            for channels in column:
                for value in channels:
                    sample = await host.command(LOAD_WEIGHT, value)
                    check_status(sample, ready=1, busy=0, result_valid=0)


@cocotb.test()
async def test_convolution_and_command_timing_through_pins(dut):
    host = HostDriver(dut)
    await reset_enabled(host)
    await host.command(CLEAR)
    await load_known_answer_tile(host)

    before, after = await host.step(COMPUTE, reserved=1)
    check_status(before, ready=1, busy=0, result_valid=0)
    check_status(after, ready=0, busy=1, result_valid=0)

    # Present reads across the busy span. E37 releases ready after the edge,
    # and the read at E38 observes that ready before the edge.
    for cycle in range(1, 38):
        before, after = await host.step(READ_RESULT, reserved=1)
        check_status(before, ready=0, busy=1, result_valid=0)
        check_status(after, ready=int(cycle == 37), busy=int(cycle != 37), result_valid=0)

    before, after = await host.step(READ_RESULT, reserved=1)
    check_status(before, ready=1, busy=0, result_valid=0)
    check_status(after, ready=1, busy=0, result_valid=1)
    check_result(after, EXPECTED_RESULT[0])
    for index, expected in enumerate(EXPECTED_RESULT[1:], start=1):
        before, after = await host.step(READ_RESULT, reserved=index % 2)
        check_status(before, ready=1, busy=0, result_valid=1)
        check_status(after, ready=1, busy=0, result_valid=1)
        check_result(after, expected)

    before, after = await host.step(READ_RESULT)
    check_status(before, ready=1, busy=0, result_valid=1)
    check_status(after, ready=1, busy=0, result_valid=0)
    assert after.result_data == EXPECTED_RESULT[-1]


@cocotb.test()
async def test_deselection_preserves_inflight_compute_and_reset(dut):
    host = HostDriver(dut)
    await reset_enabled(host)

    before, after = await host.step(LOAD_ACT, 0x46, ena=0, reserved=1)
    check_status(before, ready=0, busy=0, result_valid=0)
    check_status(after, ready=0, busy=0, result_valid=0)
    _, after = await host.step(ena=1)
    check_status(after, ready=1, busy=0, result_valid=0)

    await load_known_answer_tile(host)
    after = await host.command(COMPUTE)
    check_status(after, ready=0, busy=1, result_valid=0)
    for cycle in range(1, 38):
        before, after = await host.step(CLEAR, ena=0)
        check_status(before, ready=0, busy=1, result_valid=0)
        check_status(after, ready=0, busy=int(cycle != 37), result_valid=0)

    _, after = await host.step(CLEAR)
    check_status(after, ready=0, busy=0, result_valid=0)
    _, after = await host.step(READ_RESULT)
    check_status(after, ready=0, busy=0, result_valid=0)

    _, after = await host.step(READ_RESULT, ena=1)
    check_result(after, EXPECTED_RESULT[0])
    after = await host.command(READ_RESULT)
    check_result(after, EXPECTED_RESULT[1])

    # Deselection cannot hide the previous read. Reset clears it at the next edge.
    before, after = await host.step(ena=0, rst_n=0)
    check_status(before, ready=0, busy=0, result_valid=1)
    check_result(before, EXPECTED_RESULT[1])
    check_status(after, ready=0, busy=0, result_valid=0)
    assert after.result_data == 0

    _, after = await host.step(CLEAR, rst_n=1)
    check_status(after, ready=0, busy=0, result_valid=0)
    _, after = await host.step(ena=1)
    check_status(after, ready=1, busy=0, result_valid=0)
    for _ in EXPECTED_RESULT:
        check_result(await host.command(READ_RESULT), 0)
    after = await host.command(READ_RESULT)
    check_status(after, ready=1, busy=0, result_valid=0)

# SPDX-License-Identifier: Apache-2.0
import json
from pathlib import Path
from random import Random

import cocotb

from golden_model import convolution_group
from host_driver_a import CLEAR, COMPUTE, LOAD_ACT, LOAD_WEIGHT, READ_RESULT, REPLACE_WEIGHT, HostA

SEED = 71208


def patch(tag=0, width=4):
    # Coordinate-tagged logical tensors expose lane, row and channel swaps.
    return [[[((row * 47 + column * 19 + channel * 11 + tag * 23) % 255) - 127
              for channel in range(4)] for column in range(width)] for row in range(3)]


def kernel(tag=0):
    return [[[[((row * 43 + column * 31 + channel * 17 + output * 61 + tag * 7) % 255) - 127
               for output in range(2)] for channel in range(4)] for column in range(3)] for row in range(3)]


def pack_a(tensor):
    # HWC packing applies equally to the full four columns and the two new ones;
    # physical bank order does not determine either host stream.
    return [value for row in tensor for pixel in row for value in pixel]


def pack_w(tensor):
    return [value for row in tensor for pixel in row for channel in pixel for value in channel]


def sums(a, w):
    # Independent signed arithmetic over logical output/kernel coordinates.
    # No RTL counter, bank selector or observed address participates here.
    return tuple(sum(a[y][position + x][channel] * w[y][x][channel][output]
                     for y in range(3) for x in range(3) for channel in range(4))
                 for position in range(2) for output in range(2))


def expected_operands(a, w):
    # Tensor coordinates specify every issued operand, including row boundaries.
    return [(a[y][x][channel], a[y][x + 1][channel], *w[y][x][channel])
            for y in range(3) for x in range(3) for channel in range(4)]


def signed8(value):
    return value if value < 128 else value - 256


async def read_context(host, context, expected, *, shuffled=False):
    # Serialize mathematical sums in the approved lane/byte order, then test
    # registered E..E+1 responses on repeated and consecutive addressed reads.
    expected_bytes = b"".join(int(value).to_bytes(4, "little", signed=True) for value in expected)
    order = list(range(16))
    if shuffled:
        Random(923 + context).shuffle(order)
        order += [15, 0, 15, 7]
    for byte in order:
        before, after = await host.step(READ_RESULT, context | (byte << 3))
        assert before["ready"] and not before["busy"]
        assert after["result_valid"] == 1
        assert after["result_data"] == expected_bytes[byte], (context, byte, expected, after)
    _, after = await host.step()
    assert after["result_valid"] == 0


async def read_all(host, expected):
    for context in range(4):
        await read_context(host, context, expected[context], shuffled=True)


async def compute(host, a, w, context, *, reuse=False, refill=None, finish_edge=None,
                  deselect_edges=(), probe_busy=True, drain_opcode=None):
    # E0 is acceptance only. All assertions below refer to pre-edge issue/commit
    # strobes and post-edge busy/results, avoiding a one-cycle sampling ambiguity.
    acceptance_edge = host.edge
    before, after = await host.step(COMPUTE, context | (8 if reuse else 0))
    assert before["ready"] and not before["busy"] and not before["issue"] and not before["accumulate"]
    assert after["busy"] == 1
    base = before["active_base"]
    operands = expected_operands(a, w)
    writes = 0
    rotations = 0
    schedule = {} if refill is None else refill
    busy_opcodes = (CLEAR, LOAD_WEIGHT, COMPUTE, READ_RESULT, 5, REPLACE_WEIGHT, 7)
    if not reuse:
        busy_opcodes += (LOAD_ACT,)
    for edge in range(1, 38):
        # Invalid or deselected requests must not advance accepted-byte counts.
        # Explicit drain probes cover command rejection on the final commit.
        if edge == 37 and drain_opcode is not None:
            opcode, value, valid = drain_opcode, 0xFF, True
        elif edge in deselect_edges:
            opcode, value, valid = LOAD_ACT, 0xDE, True
        elif edge in schedule:
            opcode, value, valid = LOAD_ACT, schedule[edge], True
        elif reuse and refill is not None and writes == 24:
            opcode, value, valid = LOAD_ACT, 0x66, True
        elif reuse and refill is not None and edge % 5 == 0:
            opcode, value, valid = LOAD_ACT, 0x99, False
        else:
            opcode, value, valid = (busy_opcodes[(edge - 1) % len(busy_opcodes)] if probe_busy else None), 0xFF ^ edge, True
        before, after = await host.step(opcode, value, valid=valid, ena=int(edge not in deselect_edges))
        assert before["busy"] == 1, f"busy fell before E{edge}"
        assert before["issue"] == int(edge <= 36), f"issue E{edge}"
        assert before["accumulate"] == int(edge >= 2), f"commit E{edge}"
        assert before["compute_context"] == context, f"context not held at E{edge}"
        assert before["active_base"] == base, f"early/duplicate rotation E{edge}"
        if edge <= 36:
            actual = tuple(signed8(before[name]) for name in ("act0", "act1", "weight0", "weight1"))
            assert actual == operands[edge - 1], (edge, operands[edge - 1], actual)
        eligible = reuse and opcode == LOAD_ACT and writes < 24 and edge not in deselect_edges
        assert before["ready"] == int(eligible), (edge, opcode, writes, before)
        accepted_write = bool(eligible and valid)
        assert before["act_write_en"] == int(accepted_write)
        assert before["weight_write_en"] == 0
        if accepted_write:
            assert edge in schedule, "unscheduled accepted refill"
            writes += 1
        # Count this edge's accepted write before predicting rotation, so the
        # E37-coincident final byte is treated the same as early completion.
        rotation_expected = edge == 37 and writes == 24 and reuse
        assert before["rotation"] == int(rotation_expected), (edge, writes, before)
        rotations += before["rotation"]
        assert after["busy"] == int(edge != 37)
        assert not after["result_valid"]
    awaitable_end = finish_edge if finish_edge is not None else 37
    for edge in range(38, awaitable_end + 1):
        # Busy has already fallen; pending ownership still frames a 24-byte
        # refill. The final late write rotates without another command edge.
        assert edge in schedule
        before, after = await host.step(LOAD_ACT, schedule[edge], ena=1)
        assert before["ready"] and not before["busy"]
        assert not before["issue"] and not before["accumulate"]
        assert before["act_write_en"] == 1
        writes += 1
        assert before["rotation"] == int(writes == 24)
        rotations += before["rotation"]
    if reuse and writes == 24:
        assert rotations == 1
        assert after["active_base"] == (base + 2) % 6
    else:
        assert rotations == 0
    return {"issues": 36, "commits": 36, "refill_bytes": writes,
            "elapsed_after_E0": awaitable_end, "rotations": rotations,
            "compute_acceptance_edge": acceptance_edge, "last_edge": host.edge - 1}


@cocotb.test()
async def busy_rejection_matrix_through_final_commit(dut):
    # Exercise every forbidden final-edge command with valid operands and sums;
    # reads after each run expose unintended clear, replacement or extra commit.
    host = HostA(dut, "busy-matrix")
    await host.reset()
    w = kernel(17)
    await host.load(LOAD_WEIGHT, pack_w(w))
    expected = [(0, 0, 0, 0)] * 4
    for opcode in range(8):
        a = patch(20 + opcode)
        await host.load(LOAD_ACT, pack_a(a))
        context = opcode % 4
        await compute(host, a, w, context, drain_opcode=opcode)
        expected[context] = tuple(x + y for x, y in zip(expected[context], sums(a, w)))
        await read_all(host, expected)
    a = patch(40)
    await host.load(LOAD_ACT, pack_a(a))
    for opcode in (CLEAR, LOAD_WEIGHT, COMPUTE, READ_RESULT, 5, REPLACE_WEIGHT, 7):
        new = patch(50 + opcode, width=2)
        await compute(host, a, w, 1, reuse=True,
                      refill=dict(zip(range(1, 25), pack_a(new))), drain_opcode=opcode)
        expected[1] = tuple(x + y for x, y in zip(expected[1], sums(a, w)))
        await read_all(host, expected)
        a = [a[row][2:] + new[row] for row in range(3)]
    await compute(host, a, w, 2)
    expected[2] = tuple(x + y for x, y in zip(expected[2], sums(a, w)))
    await read_all(host, expected)


@cocotb.test()
async def weight_reuse_contexts_signed_and_lanes(dut):
    # Bring up bit-3-clear operation first: resident weights, context retention,
    # INT8 extrema, wide sums, cancellation and one impulse per reduction slot.
    host = HostA(dut, "contexts")
    await host.reset()
    expected = [(0, 0, 0, 0) for _ in range(4)]
    w = kernel(2)
    await host.load(LOAD_WEIGHT, pack_w(w))
    for chunk in range(2):
        for context in (2, 0, 3, 1):
            a = patch(context + 4 * chunk)
            await host.load(LOAD_ACT, pack_a(a))
            await compute(host, a, w, context)
            expected[context] = tuple(x + y for x, y in zip(expected[context], sums(a, w)))
    assert len(set(expected)) == 4
    await read_all(host, expected)
    await host.idle(CLEAR)
    await read_all(host, [(0, 0, 0, 0)] * 4)
    for activation, weights in ((-128, (-128, 127)), (127, (-128, 127))):
        await host.idle(CLEAR)
        a = [[[activation] * 4 for _ in range(4)] for _ in range(3)]
        w = [[[list(weights) for _ in range(4)] for _ in range(3)] for _ in range(3)]
        await host.load(LOAD_ACT, pack_a(a))
        await host.load(LOAD_WEIGHT, pack_w(w))
        await compute(host, a, w, 3)
        expected_extrema = tuple(36 * activation * weights[o] for p in range(2) for o in range(2))
        assert min(expected_extrema) < -32768 and max(expected_extrema) > 32767
        await read_context(host, 3, expected_extrema)
    await host.idle(CLEAR)
    a = [[[127] * 4 for _ in range(4)] for _ in range(3)]
    w = [[[[0, 0] for _ in range(4)] for _ in range(3)] for _ in range(3)]
    w[0][0][0] = [-128, 127]
    w[1][1][1] = [1, 1]
    w[2][2][3] = [127, -128]
    await host.load(LOAD_ACT, pack_a(a))
    await host.load(LOAD_WEIGHT, pack_w(w))
    await compute(host, a, w, 0)
    await read_context(host, 0, (0, 0, 0, 0))
    for y in range(3):
        for x in range(3):
            for channel in range(4):
                await host.idle(CLEAR)
                a = [[[0] * 4 for _ in range(4)] for _ in range(3)]
                w = [[[[0, 0] for _ in range(4)] for _ in range(3)] for _ in range(3)]
                a[y][x][channel], a[y][x + 1][channel] = -7, 11
                w[y][x][channel] = [-13, 17]
                await host.load(LOAD_ACT, pack_a(a))
                await host.load(LOAD_WEIGHT, pack_w(w))
                await compute(host, a, w, 1)
                await read_context(host, 1, (91, -119, -143, 187))


@cocotb.test()
async def refill_early_coincident_late_and_ring_wrap(dut):
    # Six advances wrap the physical ring twice; each next patch comes from
    # image coordinates, independent of whichever banks the RTL reports.
    host = HostA(dut, "rotation")
    await host.reset()
    image = patch(7, width=16)
    w = kernel(9)
    await host.load(LOAD_WEIGHT, pack_w(w))
    await host.load(LOAD_ACT, pack_a([row[:4] for row in image]))
    expected = [(0, 0, 0, 0)] * 4
    measurements = []
    schedules = (list(range(1, 25)), list(range(1, 24)) + [37], list(range(1, 20)) + list(range(38, 43)),
                 [edge for edge in range(1, 33) if edge % 4 != 0], list(range(1, 25)), list(range(1, 25)))
    for index, arrivals in enumerate(schedules):
        a = [row[2 * index:2 * index + 4] for row in image]
        new = [row[2 * index + 4:2 * index + 6] for row in image]
        schedule = dict(zip(arrivals, pack_a(new)))
        context = index % 4
        measurements.append(await compute(host, a, w, context, reuse=True, refill=schedule, finish_edge=max(37, max(arrivals))))
        expected[context] = tuple(x + y for x, y in zip(expected[context], sums(a, w)))
    a = [row[12:16] for row in image]
    await compute(host, a, w, 2)
    expected[2] = tuple(x + y for x, y in zip(expected[2], sums(a, w)))
    await read_all(host, expected)
    for index, measurement in enumerate(measurements):
        if index + 1 < len(measurements):
            interval = measurements[index + 1]["compute_acceptance_edge"] - measurement["compute_acceptance_edge"]
            measurement["observed_next_acceptance_interval"] = interval
            assert interval == measurement["elapsed_after_E0"] + 1
    Path("sim_build/option_a/schedule-measurements.json").write_text(json.dumps({
        "reference": "docs/phase_7_implementation_brief.md E0-E37 and phase7_schedule.py full-rate assumptions",
        "observed": measurements, "expected_full_rate_compute_acceptance_interval": 38,
        "expected_late_interval": 43, "note": "elapsed work counted once; readout and initial loads outside each measured compute"}, indent=2) + "\n")


@cocotb.test()
async def pending_refill_weight_replacement_and_stale_payload(dut):
    # Replacement affects weights only, even during an unfinished idle refill.
    # Premature computes must not resurrect stale payload from either store.
    host = HostA(dut, "replacement")
    await host.reset()
    a, w, fresh = patch(11), kernel(3), kernel(8)
    await host.load(LOAD_ACT, pack_a(a)[:19])
    await host.load(LOAD_WEIGHT, pack_w(w))
    await host.idle(REPLACE_WEIGHT)
    await host.idle(COMPUTE, 0)
    await host.load(LOAD_WEIGHT, pack_w(w)[:-1])
    await host.idle(COMPUTE, 0)
    await host.load(LOAD_ACT, pack_a(a)[19:])
    await host.idle(COMPUTE, 0)
    await host.idle(LOAD_WEIGHT, pack_w(w)[-1])
    next_columns = patch(13, width=2)
    refill = pack_a(next_columns)
    await compute(host, a, w, 0, reuse=True, refill=dict(zip(range(1, 11), refill[:10])))
    await host.idle(COMPUTE, 1)
    await host.idle(REPLACE_WEIGHT)
    await read_context(host, 0, sums(a, w))
    await host.load(LOAD_ACT, refill[10:17])
    await host.load(LOAD_WEIGHT, pack_w(fresh)[:35])
    await host.idle(COMPUTE, 1)
    await host.load(LOAD_ACT, refill[17:])
    await host.idle(COMPUTE, 1)
    await host.load(LOAD_WEIGHT, pack_w(fresh)[35:])
    next_patch = [a[y][2:] + next_columns[y] for y in range(3)]
    await host.idle(REPLACE_WEIGHT)
    await host.idle(COMPUTE, 1)
    await host.load(LOAD_WEIGHT, pack_w(fresh))
    await compute(host, next_patch, fresh, 1)
    await read_context(host, 0, sums(a, w))
    await read_context(host, 1, sums(next_patch, fresh))
    await host.idle(COMPUTE, 2)
    await host.load(LOAD_ACT, pack_a(patch(99))[:-1])
    await host.idle(COMPUTE, 2)
    await read_context(host, 2, (0, 0, 0, 0))
    await host.idle(LOAD_ACT, pack_a(patch(99))[-1])
    await compute(host, patch(99), fresh, 2)
    await read_context(host, 2, sums(patch(99), fresh))


@cocotb.test()
async def malformed_commands_counts_and_addressed_readout(dut):
    # Full-count sentinels must reject extra writes without wrapping. Invalid
    # fields handshake in idle but cannot start compute or return a valid byte.
    host = HostA(dut, "protocol")
    await host.reset()
    a, w = patch(4), kernel(4)
    for index in range(72):
        if index < 48:
            await host.idle(LOAD_ACT, pack_a(a)[index])
        await host.idle(LOAD_WEIGHT, pack_w(w)[index])
    before_counts = host.sample()
    for opcode in (LOAD_ACT, LOAD_WEIGHT):
        for _ in range(3):
            await host.idle(opcode, 0xEE)
    assert host.sample()["act_count"] == before_counts["act_count"] == 48
    assert host.sample()["weight_count"] == 72
    for context in range(4, 8):
        for hint in (0, 8):
            await host.idle(COMPUTE, context | hint)
        after = await host.idle(READ_RESULT, context | (15 << 3))
        assert not after["result_valid"]
    for bit in range(4, 8):
        await host.idle(COMPUTE, 1 << bit)
    for context in range(4):
        after = await host.idle(READ_RESULT, 128 | context)
        assert not after["result_valid"]
    for opcode in (5, 7):
        for value in (0, 255):
            await host.idle(opcode, value)
    await host.idle(CLEAR, valid=False)
    await host.idle(REPLACE_WEIGHT, valid=False)
    await compute(host, a, w, 3)
    await read_context(host, 3, sums(a, w), shuffled=True)
    for invalid in (4, 5, 6, 7, 0x80, 0x83):
        _, after = await host.step(READ_RESULT, 3)
        assert after["result_valid"]
        _, after = await host.step(READ_RESULT, invalid)
        assert not after["result_valid"]
    for context in (0, 3, 1, 3, 2, 3):
        await read_context(host, context, sums(a, w) if context == 3 else (0, 0, 0, 0))
    await host.idle(CLEAR)
    await read_all(host, [(0, 0, 0, 0)] * 4)
    await host.idle(COMPUTE)
    await host.load(LOAD_ACT, pack_a(a))
    await host.idle(COMPUTE)
    await host.load(LOAD_WEIGHT, pack_w(w))
    await compute(host, a, w, 0)
    await read_context(host, 0, sums(a, w))


@cocotb.test()
async def reset_issue_drain_partial_refill_and_deselection(dut):
    # Abort at issue, drain and late refill boundaries; subsequent idle clocks
    # prove stale products cannot commit. Deselection blocks writes, not drain.
    host = HostA(dut, "reset")
    await host.reset()
    a, w = patch(2), kernel(1)
    for reset_edge in (1, 18, 37, 40):
        await host.load(LOAD_ACT, pack_a(a))
        await host.load(LOAD_WEIGHT, pack_w(w))
        await host.step(COMPUTE, 10)
        for edge in range(1, reset_edge):
            await host.step(LOAD_ACT if edge <= 8 else None, edge)
        await host.reset()
        for _ in range(40):
            before, after = await host.step()
            assert not before["issue"] and not before["accumulate"] and not after["busy"]
        await read_all(host, [(0, 0, 0, 0)] * 4)
        await host.idle(COMPUTE)
    await host.load(LOAD_ACT, pack_a(a))
    await host.load(LOAD_WEIGHT, pack_w(w))
    _, after = await host.step(CLEAR, ena=0)
    assert after["ready"] == 0
    await host.step(ena=1)
    new = patch(8, width=2)
    arrivals = [edge for edge in range(1, 30) if edge not in (3, 7, 12, 18, 25)]
    schedule = dict(zip(arrivals, pack_a(new)))
    await compute(host, a, w, 2, reuse=True, refill=schedule, deselect_edges=(3, 7, 12, 18, 25))
    next_patch = [a[y][2:] + new[y] for y in range(3)]
    await compute(host, next_patch, w, 1)
    await read_context(host, 2, sums(a, w))
    await read_context(host, 1, sums(next_patch, w))


def host_chunk(image, weights, y, x, output, channel_base, zero):
    # Host-only padding and tails form complete fixed-size chunks. The unchanged
    # full-image convolution oracle below reduces real channels independently.
    channels, outputs = len(image[0][0]), len(weights[0][0][0])
    a = [[[image[row][column][channel] if 0 <= row < len(image) and 0 <= column < len(image[0]) and channel < channels else zero
           for channel in range(channel_base, channel_base + 4)] for column in range(x - 1, x + 3)] for row in range(y - 1, y + 2)]
    w = [[[[weights[ky][kx][channel][o] if channel < channels and o < outputs else 0
            for o in range(output, output + 2)] for channel in range(channel_base, channel_base + 4)] for kx in range(3)] for ky in range(3)]
    return a, w


@cocotb.test()
async def independent_convolution_sixteen_chunks_padding_partial_batches(dut):
    # A one-context partial batch leaves three contexts untouched. Seeded logical
    # images include 64-channel reductions, spatial padding and both channel tails.
    host = HostA(dut, "convolution")
    await host.reset()
    rng = Random(SEED)
    completed = 0
    for channels, outputs, height, width, zero in ((64, 3, 3, 5, -9), (5, 1, 1, 3, -19), (7, 3, 4, 7, 17)):
        image = [[[rng.randrange(-128, 128) for _ in range(channels)] for _ in range(width)] for _ in range(height)]
        weights = [[[[rng.randrange(-128, 128) for _ in range(outputs)] for _ in range(channels)] for _ in range(3)] for _ in range(3)]
        groups = [(0, 0, 0), (height - 1, width - 1, 2 if outputs > 2 else 0), (height // 2, 2, 0)]
        for y, x, output in groups:
            await host.idle(CLEAR)
            for base in range(0, channels, 4):
                a, w = host_chunk(image, weights, y, x, output, base, zero)
                if base:
                    await host.idle(REPLACE_WEIGHT)
                await host.load(LOAD_WEIGHT, pack_w(w))
                await host.load(LOAD_ACT, pack_a(a))
                await compute(host, a, w, 2)
            expected = convolution_group(image, weights, y, x, output, zero)
            await read_context(host, 2, expected, shuffled=True)
            for unused in (0, 1, 3):
                await read_context(host, unused, (0, 0, 0, 0))
            completed += 1
    dut._log.info("Option A directed convolution comparisons=%d seed=%d (includes 16 chunks, tails, padding, partial batch)", completed, SEED)

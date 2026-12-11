# SPDX-License-Identifier: Apache-2.0

import cocotb
from cocotb.triggers import ReadOnly, Timer


START_POSITION = {"act_addr0": 0, "act_addr1": 4, "weight_pair_index": 0, "last_iteration": 0}
WRITES_DISABLED = {"act_write_en": 0, "weight_write_en": 0}


def tagged_tile(tag):
    act_tags = iter(range(0x80, 0xB0))
    weight_tags = iter(range(0x10, 0x58))
    activations = [[[next(act_tags) ^ tag for _ in range(4)] for _ in range(4)] for _ in range(3)]
    weights = [
        [[[next(weight_tags) ^ tag for _ in range(2)] for _ in range(4)] for _ in range(3)]
        for _ in range(3)
    ]
    return activations, weights


def expected_iterations(activations, weights):
    # Derive byte positions from tensor coordinates in host load order.
    activation_coordinates = [
        (row, column, channel)
        for row, patch_row in enumerate(activations)
        for column, pixel in enumerate(patch_row)
        for channel, _ in enumerate(pixel)
    ]
    # Walk the kernel tensor and fetch the adjacent spatial inputs directly.
    iterations = []
    for ky, kernel_row in enumerate(weights):
        for kx, kernel_column in enumerate(kernel_row):
            for ci, weight_pair in enumerate(kernel_column):
                left_pixel = activations[ky][kx]
                right_pixel = activations[ky][kx + 1]
                iterations.append({
                    "act_addr0": activation_coordinates.index((ky, kx, ci)),
                    "act_addr1": activation_coordinates.index((ky, kx + 1, ci)),
                    "weight_pair_index": len(iterations),
                    "last_iteration": 0,
                    "act0": left_pixel[ci],
                    "act1": right_pixel[ci],
                    "weight0": weight_pair[0],
                    "weight1": weight_pair[1],
                })
    iterations[-1]["last_iteration"] = 1
    return iterations


def check_signals(dut, expected, step):
    for name, expected_value in expected.items():
        value = getattr(dut, name).value
        assert value.is_resolvable, f"{step}: {name} expected {expected_value}, got {value}"
        actual = int(value)
        assert actual == expected_value, f"{step}: {name} expected {expected_value}, got {actual}"


async def edge(
    dut, step, *, before=None, after=None, load_act=False, load_weight=False,
    write_data=0, advance=False, clear=False,
):
    # Drive while the clock is low. The settled values seen below are the
    # operands and write controls that the rising edge will consume.
    dut.clk.value = 0
    dut.clear_operands.value = int(clear)
    dut.load_act.value = int(load_act)
    dut.load_weight.value = int(load_weight)
    dut.write_data.value = write_data
    dut.advance_issue.value = int(advance)
    await Timer(5, unit="ns")
    if before is not None:
        check_signals(dut, before, f"{step} before edge")

    dut.clk.value = 1
    # Read the newly selected values after registers and read muxes settle.
    # The timer returns the driver to a phase where it can change inputs.
    await ReadOnly()
    if after is not None:
        check_signals(dut, after, f"{step} after edge")
    await Timer(5, unit="ns")


async def load_byte(dut, buffer, value, counts, *, accepted=True):
    # Check the current write address before comparing the post-edge counts.
    before = {**counts, **WRITES_DISABLED}
    after = {**counts}
    count = f"{buffer}_count"
    if accepted:
        before[f"{buffer}_write_en"] = 1
        before[f"{buffer}_write_addr"] = counts[count]
        after[count] += 1
    await edge(
        dut, f"{buffer} request at count {counts[count]}", before=before, after=after,
        load_act=buffer == "act", load_weight=buffer == "weight", write_data=value,
    )
    return after


async def load_tile(dut, activations, weights, *, finish_weights_first):
    # Flatten both tensors in host order and vary which buffer reaches capacity first.
    act_bytes = [value for row in activations for pixel in row for value in pixel]
    weight_bytes = [value for row in weights for column in row for pair in column for value in pair]
    counts = {"act_count": 0, "weight_count": 0}
    interleaved_act_count = len(act_bytes) - int(finish_weights_first)
    for index, weight in enumerate(weight_bytes):
        if index < interleaved_act_count:
            counts = await load_byte(dut, "act", act_bytes[index], counts)
        if index == len(act_bytes) and not finish_weights_first:
            await load_byte(dut, "act", 0xFF, counts, accepted=False)
        counts = await load_byte(dut, "weight", weight, counts)
        if index == 5:
            await edge(dut, "idle between loads", before={**counts, **WRITES_DISABLED}, after=counts)
    await load_byte(dut, "weight", 0xFF, counts, accepted=False)
    if finish_weights_first:
        counts = await load_byte(dut, "act", act_bytes[-1], counts)
        await load_byte(dut, "act", 0xFF, counts, accepted=False)
    return counts


async def sweep_tile(dut, iterations, counts):
    # Check current operands before issue and the next selection after issue.
    for index, iteration in enumerate(iterations):
        current = {**iteration, **counts, **WRITES_DISABLED}
        next_iteration = iterations[min(index + 1, len(iterations) - 1)]
        if index == 11:
            await edge(dut, "stall immediately before the first row transition", before=current, after=current)
        await edge(
            dut, f"issue iteration {index}", before=current,
            after={**current, **next_iteration}, advance=True,
        )
    final = {**iterations[-1], **counts, **WRITES_DISABLED}
    await edge(dut, "idle at the final iteration", before=final, after=final)
    await edge(dut, "extra advance at the final iteration", before=final, after=final, advance=True)


@cocotb.test()
async def test_interleaved_load_bounds_and_two_complete_sweeps(dut):
    cleared = {"act_count": 0, "weight_count": 0, **START_POSITION, **WRITES_DISABLED}
    await edge(dut, "startup clear", clear=True, after=cleared)
    for tile_tag, finish_weights_first in ((0, False), (0x80, True)):
        activations, weights = tagged_tile(tile_tag)
        counts = await load_tile(dut, activations, weights, finish_weights_first=finish_weights_first)
        assert counts == {"act_count": 48, "weight_count": 72}
        iterations = expected_iterations(activations, weights)
        assert len(iterations) == 36
        await sweep_tile(dut, iterations, counts)
        await edge(dut, "clear completed tile", clear=True, after=cleared)


@cocotb.test()
async def test_synchronous_clear_overrides_load_and_advance(dut):
    # Leave space in both buffers and move off the first iteration so clear
    # has to override a permitted write and a pending address advance.
    zero_counts = {"act_count": 0, "weight_count": 0}
    cleared = {**zero_counts, **START_POSITION, **WRITES_DISABLED}
    second_position = {"act_addr0": 1, "act_addr1": 5, "weight_pair_index": 1, "last_iteration": 0}
    await edge(dut, "startup clear", clear=True, after=cleared)
    for buffer in ("act", "weight"):
        counts = await load_byte(dut, "act", 0xA5, zero_counts)
        counts = await load_byte(dut, "weight", 0xD4, counts)
        await edge(dut, "advance from the start", advance=True, after=second_position)
        await edge(
            dut, f"clear with pending {buffer} load and issue advance",
            clear=True, advance=True, load_act=buffer == "act", load_weight=buffer == "weight",
            write_data=0xFF, before={**counts, **second_position, **WRITES_DISABLED}, after=cleared,
        )

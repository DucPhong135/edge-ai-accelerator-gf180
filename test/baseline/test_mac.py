# SPDX-License-Identifier: Apache-2.0

import cocotb
from cocotb.triggers import ReadOnly, Timer


LANES = ("acc00", "acc01", "acc10", "acc11")
ZERO = (0, 0, 0, 0)
IDLE_OPERANDS = ((19, -23), (-31, 37))


def dot_products(*committed_operands):
    # Sum the committed activation/weight pairs for each specified output lane.
    return tuple(
        sum(activations[position] * weights[channel] for activations, weights in committed_operands)
        for position in range(2)
        for channel in range(2)
    )


def check_accumulators(dut, expected, step):
    for name, expected_value in zip(LANES, expected):
        actual_value = getattr(dut, name).value.to_signed()
        assert actual_value == expected_value, (
            f"{step}: {name} expected {expected_value}, got {actual_value}"
        )


async def edge(
    dut, step, expected, *, operands=IDLE_OPERANDS, issue=False,
    accumulate=False, clear=False, before=None,
):
    # Drive operands and strobes while the clock is low so they settle before issue.
    activations, weights = operands
    dut.clk.value = 0
    dut.clear_acc.value = int(clear)
    dut.issue.value = int(issue)
    dut.accumulate.value = int(accumulate)
    dut.act0.value, dut.act1.value = activations
    dut.weight0.value, dut.weight1.value = weights
    await Timer(5, unit="ns")
    if before is not None:
        check_accumulators(dut, before, f"{step} before rising edge")

    dut.clk.value = 1
    # Sample after the rising-edge register updates settle. Advance out of ReadOnly
    # before the next call drives new inputs.
    await ReadOnly()
    check_accumulators(dut, expected, step)
    await Timer(5, unit="ns")


@cocotb.test()
async def test_lane_mapping_and_back_to_back_issue(dut):
    first = ((-128, 127), (-128, -1))
    second = ((-2, 3), (5, -7))
    first_total = (16384, 128, -16256, -127)
    both_total = (16374, 142, -16241, -148)

    await edge(dut, "startup clear", ZERO, clear=True)
    await edge(dut, "E1 issue", ZERO, operands=first, issue=True)
    await edge(
        dut, "E2 commit first and issue second", first_total,
        operands=second, issue=True, accumulate=True,
    )
    await edge(dut, "E3 drain", both_total, accumulate=True)
    await edge(dut, "E4 idle", both_total)


@cocotb.test()
async def test_signed_extrema_use_full_accumulator_width(dut):
    extremes = ((-128, 127), (-128, 127))
    expected_total = dot_products(extremes, extremes, extremes)

    await edge(dut, "startup clear", ZERO, clear=True)
    await edge(dut, "issue first", ZERO, operands=extremes, issue=True)
    await edge(
        dut, "issue second", dot_products(extremes),
        operands=extremes, issue=True, accumulate=True,
    )
    await edge(
        dut, "issue third", dot_products(extremes, extremes),
        operands=extremes, issue=True, accumulate=True,
    )
    await edge(dut, "drain to sums outside INT16", expected_total, accumulate=True)


@cocotb.test()
async def test_bubbles_drain_retention_and_cancellation(dut):
    first = ((0, -7), (6, -11))
    second = ((6, 7), (6, -11))
    third = ((-6, 0), (6, -11))
    first_total = dot_products(first)
    first_two = dot_products(first, second)

    await edge(dut, "startup clear", ZERO, clear=True)
    await edge(dut, "first burst issue", ZERO, operands=first, issue=True)
    await edge(dut, "first burst drain", first_total, accumulate=True)
    await edge(dut, "bubble between bursts", first_total)
    await edge(dut, "second burst issue", first_total, operands=second, issue=True)
    await edge(
        dut, "commit second and issue third", first_two,
        operands=third, issue=True, accumulate=True,
    )
    await edge(dut, "second burst drain cancels all sums", ZERO, accumulate=True)
    await edge(dut, "idle after cancellation", ZERO)


@cocotb.test()
async def test_clear_wins_with_a_pending_product(dut):
    first = ((3, -4), (5, 7))
    pending = ((-7, 8), (11, -13))
    after_clear = ((2, -3), (-4, 5))
    first_total = dot_products(first)
    after_clear_total = dot_products(after_clear)

    await edge(dut, "startup clear", ZERO, clear=True)
    await edge(dut, "issue first", ZERO, operands=first, issue=True)
    await edge(
        dut, "commit first and issue pending product", first_total,
        operands=pending, issue=True, accumulate=True,
    )
    await edge(
        dut, "clear with both strobes asserted", ZERO,
        issue=True, accumulate=True, clear=True, before=first_total,
    )
    # Check capture suppression directly while honoring the driver's validity flush.
    for pe_name, pending_product in zip(("pe00", "pe01", "pe10", "pe11"), dot_products(pending)):
        actual_product = getattr(dut, pe_name).registered_product.value.to_signed()
        assert actual_product == pending_product, (
            f"{pe_name}: clear should hold product {pending_product}, got {actual_product}"
        )

    await edge(dut, "idle after the driver discards pending validity", ZERO)
    await edge(dut, "issue after clear", ZERO, operands=after_clear, issue=True)
    await edge(dut, "commit only the post-clear product", after_clear_total, accumulate=True)
    await edge(dut, "hold the post-clear result", after_clear_total)

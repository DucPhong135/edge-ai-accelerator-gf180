"""Independent integer model shared by the Cocotb tests and host demo."""

WEIGHTS = (0, 1, -1, 0)


def signed_result(raw):
    return raw - 65536 if raw >= 32768 else raw


def next_sum(previous, activation, weight_code, *, reset_n, enable, clear, valid):
    if not reset_n:
        return 0
    if not enable:
        return previous
    if clear:
        return 0
    if valid:
        return (previous + activation * WEIGHTS[weight_code]) % 65536
    return previous


if __name__ == "__main__":
    vector = [(12, 1), (-5, 2), (-128, 2), (127, 0)]
    accumulator = 0
    for activation, code in vector:
        accumulator = next_sum(
            accumulator, activation, code,
            reset_n=True, enable=True, clear=False, valid=True,
        )
    print(f"lo=0x{accumulator & 255:02x} hi=0x{accumulator >> 8:02x}")
    print(f"dot product = {signed_result(accumulator)}")

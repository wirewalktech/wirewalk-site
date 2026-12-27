#!/usr/bin/env python3
"""Compare preserved and flushed binary16 inputs in a CPU arithmetic fixture."""
import math
import struct

MIN_NORMAL = 2.0 ** -14


def binary16(value):
    return struct.unpack(">e", struct.pack(">e", value))[0]


def flush_subnormal(value):
    if 0.0 < abs(value) < MIN_NORMAL:
        return math.copysign(0.0, value)
    return value


def products(left, right, terms):
    a, b = binary16(left), binary16(right)
    return (
        terms * a * b,
        terms * flush_subnormal(a) * flush_subnormal(b),
    )


def main():
    cases = [
        ("normal_control", 2.0 ** -14, 2.0 ** 4),
        ("left_subnormal", 2.0 ** -16, 2.0 ** 4),
        ("right_subnormal", 2.0 ** 4, -(2.0 ** -16)),
        ("rounded_to_zero", 2.0 ** -26, 2.0 ** 4),
    ]
    print("case,binary16_inputs,preserving,flushing")
    for name, left, right in cases:
        preserved, flushed = products(left, right, 32)
        inputs = f"{binary16(left):.9g}*{binary16(right):.9g}"
        print(f"{name},{inputs},{preserved:.9g},{flushed:.9g}")


if __name__ == "__main__":
    main()

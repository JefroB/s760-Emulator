"""crt0 copy/zero table coalescing (task #449).

Unit and property tests for ``coalesce_rows``: merged tables must leave
exactly the same RAM contents as the per-section rows, and must never write a
byte that no original row writes.
"""
import random

import pytest

from compiler.s760_startup import coalesce_rows, startup_source


def _simulate(copies, zeros, address, source):
    """Run crt0's copy loop, then its zero loop, against a byte dict."""
    ram = {}
    for load, run, size in copies:
        for i in range(size):
            ram[address[run] + i] = source[address[load] + i]
    for run, size in zeros:
        for i in range(size):
            ram[address[run] + i] = 0
    return ram


def test_adjacent_copy_rows_merge_into_one():
    address = {"l0": 0x9000, "r0": 0x3000, "l1": 0x9004, "r1": 0x3004}
    copies, zeros = coalesce_rows([("l0", "r0", 4), ("l1", "r1", 2)], [], address)
    assert copies == [("l0", "r0", 6)]
    assert zeros == []


def test_copy_rows_stay_separate_when_load_is_not_contiguous():
    address = {"l0": 0x9000, "r0": 0x3000, "l1": 0x9010, "r1": 0x3004}
    copies, _ = coalesce_rows([("l0", "r0", 4), ("l1", "r1", 2)], [], address)
    assert copies == [("l0", "r0", 4), ("l1", "r1", 2)]


def test_rows_with_a_gap_stay_separate():
    # A gap byte belongs to no row; it may be owned by something else.
    address = {"l0": 0x9000, "r0": 0x3000, "l1": 0x9005, "r1": 0x3005, "z0": 0x4000, "z1": 0x4003}
    copies, zeros = coalesce_rows([("l0", "r0", 4), ("l1", "r1", 2)], [("z0", 2), ("z1", 1)], address)
    assert len(copies) == 2
    assert len(zeros) == 2


def test_adjacent_zero_rows_merge_regardless_of_input_order():
    address = {"a": 0x3000, "b": 0x3002, "c": 0x3005}
    _, zeros = coalesce_rows([], [("c", 1), ("a", 2), ("b", 3)], address)
    assert zeros == [("a", 6)]


def test_overlapping_duplicate_rows_are_kept_in_order():
    # COMDAT duplicates: two load images copied to the same selected run.
    address = {"l0": 0x9000, "l1": 0x9008, "r": 0x3000}
    copies, _ = coalesce_rows([("l0", "r", 4), ("l1", "r", 4)], [], address)
    assert copies == [("l0", "r", 4), ("l1", "r", 4)]


def test_partially_overlapping_copy_rows_are_rejected():
    # Sorting by run address would change which row's bytes win.
    address = {"l0": 0x9000, "l1": 0x9010, "r0": 0x3004, "r1": 0x3000}
    with pytest.raises(ValueError):
        coalesce_rows([("l0", "r0", 4), ("l1", "r1", 8)], [], address)
    # A long row that covers a later, non-adjacent row.
    address = {"l0": 0x9000, "l1": 0x9010, "l2": 0x9020, "a": 0x3000, "b": 0x3000, "c": 0x3008}
    with pytest.raises(ValueError):
        coalesce_rows([("l0", "a", 16), ("l1", "b", 4), ("l2", "c", 2)], [], address)


def test_merged_row_never_exceeds_crt0_counter_width():
    # a+b+c is 0x10000 bytes: crt0's 16-bit DEC loop cannot express that.
    address = {"a": 0x0000, "b": 0x8000, "c": 0xF800}
    _, zeros = coalesce_rows([], [("a", 0x8000), ("b", 0x7800), ("c", 0x0800)], address)
    assert zeros == [("a", 0xF800), ("c", 0x0800)]


def test_unknown_symbol_is_rejected():
    with pytest.raises(ValueError):
        coalesce_rows([], [("missing", 2)], {})


@pytest.mark.parametrize("seed", range(40))
def test_coalesced_tables_produce_identical_ram(seed):
    rng = random.Random(seed)
    address, copies, zeros = {}, [], []
    run, load = 0x3000, 0x9000
    for index in range(rng.randrange(1, 60)):
        size = rng.randrange(1, 40)
        run += rng.choice((0, 0, 0, 1, 2))
        if rng.random() < 0.5:
            load += rng.choice((0, 0, 0, 1))
            address[f"l{index}"] = load
            address[f"r{index}"] = run
            copies.append((f"l{index}", f"r{index}", size))
            load += size
        else:
            address[f"r{index}"] = run
            zeros.append((f"r{index}", size))
        run += size
    rng.shuffle(copies)
    rng.shuffle(zeros)
    source = {a: rng.randrange(256) for a in range(0x9000, load + 1)}

    merged_copies, merged_zeros = coalesce_rows(copies, zeros, address)

    assert _simulate(merged_copies, merged_zeros, address, source) == _simulate(copies, zeros, address, source)
    assert len(merged_copies) <= len(copies)
    assert len(merged_zeros) <= len(zeros)


def test_startup_source_accepts_coalesced_rows():
    address = {"l0": 0x9000, "r0": 0x3000, "l1": 0x9004, "r1": 0x3004, "z": 0x3100}
    copies, zeros = coalesce_rows([("l0", "r0", 4), ("l1", "r1", 2)], [("z", 8)], address)
    text = startup_source(fetch=[0, 16, 32, 0], data=[0, 16, 32, 0x400], copies=copies, zeros=zeros)
    assert ".word l0,r0,6" in text
    assert ".word z,8" in text

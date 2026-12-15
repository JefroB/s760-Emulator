"""Validate and summarize a native OS Next stack/bank-frame observation."""

from compiler.s760_banking import FRAME_BYTES


def summarize_high_water(observation):
    """Return byte/frame peaks; reject missing or physically impossible evidence."""
    if observation.get("armed") is not True:
        raise ValueError("stack pattern was not armed in the running OS")
    floor = observation["stack_floor"]
    top = observation["stack_top"]
    if floor != 0x1000 or top != 0x2000:
        raise ValueError("unexpected stack reservation")
    stack_addresses = [observation[name] for name in ("armed_sp", "min_sp")]
    stack_addresses += [observation[name] for name in ("min_stack_write", "first_changed_stack_byte")
                        if observation[name] is not None]
    if any(type(address) is not int or not floor <= address <= top for address in stack_addresses):
        raise ValueError("stack observation outside reserved memory")

    base = observation["bank_base"]
    end = observation["bank_end"]
    cursor = observation["bank_cursor_peak"]
    touched = observation["bank_frames_touched"]
    if any(type(value) is not int for value in (base, end, cursor, touched)):
        raise ValueError("invalid bank-frame observation")
    capacity = end - base
    bankless = base == end == cursor == touched == 0
    if not bankless and (capacity <= 0 or capacity % FRAME_BYTES
                         or not base <= cursor <= end or (cursor - base) % FRAME_BYTES
                         or not 0 <= touched <= capacity // FRAME_BYTES):
        raise ValueError("invalid bank-frame observation")

    peak_frames = max((cursor - base) // FRAME_BYTES, touched)
    used = top - min(stack_addresses)
    irq_peak = observation.get("irq_depth_peak", 0)
    if type(irq_peak) is not int or not 0 <= irq_peak <= 255:
        raise ValueError("invalid IRQ depth observation")
    return {
        "stack_used_bytes": used,
        "stack_free_bytes": top - floor - used,
        "bank_peak_frames": peak_frames,
        "bank_used_bytes": peak_frames * FRAME_BYTES,
        "bank_capacity_frames": capacity // FRAME_BYTES,
        "stack_guard_hit": observation["stack_guard_hit"] or min(stack_addresses) < 0x1108,
        "irq_depth_peak": irq_peak,
    }

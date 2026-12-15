"""Keep unused exit callback storage out of the linked OS Next image."""

import json


def test_os_next_has_no_exit_callback_tables(os_next_firmware):
    image, symbols = os_next_firmware
    build_map = json.loads((image.parent / "fixture" / "build.map.json").read_text())
    sections = {row["name"] for row in build_map["sections"]}

    callback_tables = {".bss.normal", ".bss.tls", ".bss.quick"}
    registration_symbols = {
        "atexit",
        "at_quick_exit",
        "__cxa_atexit",
        "__cxa_thread_atexit",
        "__cxa_thread_atexit_impl",
    }
    unexpected_tables = sections & callback_tables
    unexpected_registrations = symbols.keys() & registration_symbols

    assert not unexpected_tables
    assert not unexpected_registrations

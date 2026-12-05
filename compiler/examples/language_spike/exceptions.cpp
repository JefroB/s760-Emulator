// Authored task9 exception spike; full typed/nested unwinding remains task17.
extern "C" __attribute__((noinline)) void spike_throw() { throw unsigned(0x2468); }
extern "C" unsigned caught_value() {
    try { spike_throw(); return 0xbad; }
    catch (...) { return 0xe901; }
}

extern unsigned asm_xor(unsigned value);
unsigned seed_value = 0x1234;
unsigned c_compute(unsigned left, unsigned right) {
    return asm_xor(left + right);
}
unsigned seed(void) { return c_compute(seed_value, 0x0102); }

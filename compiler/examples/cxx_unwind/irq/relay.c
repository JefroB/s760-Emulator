volatile unsigned eh_c_entered,eh_c_returned;
unsigned c_relay(void (*callback)(void)){
    volatile unsigned sentinel=0x6b6b;
    ++eh_c_entered;callback();++eh_c_returned;return sentinel;
}

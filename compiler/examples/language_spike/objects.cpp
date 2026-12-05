extern "C" unsigned seed() noexcept;
template<class T> __attribute__((noinline)) T twice(T value) noexcept {
    return value + value;
}
volatile unsigned ctor_count;
struct Item {
    unsigned value;
    unsigned untouched;
    Item() noexcept : value(twice(seed())) { ++ctor_count; }
};
Item item;
extern "C" unsigned cpp_result() noexcept { return item.value + item.untouched; }
extern "C" unsigned init_count() noexcept { return ctor_count; }

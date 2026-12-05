#include "model.h"
namespace synth {
unsigned State::value=7;
unsigned overload(unsigned v) noexcept {return v+3;}
unsigned overload(unsigned long v) noexcept {return unsigned(v>>16)+5;}
unsigned other(unsigned v) noexcept {++shared;return twice(v)+State::value;}
unsigned (*identity() noexcept)(unsigned) noexcept {return &twice<unsigned>;}
unsigned *shared_address() noexcept {return &shared;}
}

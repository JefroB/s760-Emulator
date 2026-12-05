#ifndef S760_CONSOLE_H
#define S760_CONSOLE_H
#include <s760/bsp.h>
#ifdef __cplusplus
extern "C" {
#define S760_CONSOLE_NOEXCEPT noexcept
#else
#define S760_CONSOLE_NOEXCEPT
#endif
enum s760_console_policy { S760_CONSOLE_BATCH=0, S760_CONSOLE_CHECKED=1 };
/* Foreground, exclusive LCD/panel and optional CRT/pointer ownership.
 * open() inherits the IC15 controller and defaults to bounded batch transfers.
 * RC100/unknown boot profiles fail explicitly. No video timing changes.
 * close() releases ownership; it does not restore previous display contents. */
int s760_console_open(void) S760_CONSOLE_NOEXCEPT;
int s760_console_open_ex(unsigned controller,unsigned policy) S760_CONSOLE_NOEXCEPT;
int s760_console_close(void) S760_CONSOLE_NOEXCEPT;
/* Eight mirrored 26-cell rows. Uppercase A-Z, digits, and space on both screens.
 * Fixed-near, NUL-terminated strings only; invalid text is rejected before IO.
 * Short lines clear the remaining cells. Errors require close/reopen. */
int s760_console_line(unsigned row,const char *text) S760_CONSOLE_NOEXCEPT;
/* Fresh raw input; panel always works, absent pointer returns zero motion/buttons.
 * Caller chooses navigation/confirmation semantics; held buttons are not clicks. */
int s760_console_input(s760_panel_state *,s760_pointer_state *) S760_CONSOLE_NOEXCEPT;
unsigned s760_console_has_crt(void) S760_CONSOLE_NOEXCEPT;
#undef S760_CONSOLE_NOEXCEPT
#ifdef __cplusplus
}
#endif
#endif

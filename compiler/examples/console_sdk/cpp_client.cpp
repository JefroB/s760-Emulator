#include <s760/console.h>
extern "C" int console_cpp_lines() noexcept {
 int e=s760_console_line(0,"S760 SDK CHECKED DISPLAY");
 if(!e)e=s760_console_line(1,"ABCDEFGHIJKLMNOPQRSTUVWXYZ");
 if(!e)e=s760_console_line(2,"0123456789");
 if(!e)e=s760_console_line(3,"SHORT");
 if(!e)e=s760_console_line(3,"OK");
 return e;
}

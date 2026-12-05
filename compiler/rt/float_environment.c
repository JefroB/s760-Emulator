/* Fixed round-to-nearest, ties-to-even; no dynamic rounding or FP traps.
 * No sticky exception flags are exposed by this freestanding environment. */
#include "softfloat/fp_mode.h"
CRT_FE_ROUND_MODE __fe_getround(void){return CRT_FE_TONEAREST;}
int __fe_raise_inexact(void){return 0;}

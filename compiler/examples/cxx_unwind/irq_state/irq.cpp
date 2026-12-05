#include <s760/runtime.h>
extern "C" {
volatile unsigned eh_irq_counts[3],eh_irq_bad,eh_irq_phase;
extern volatile unsigned s760_irq_depth;
void s760_test_foreground();
void eh_irq_callback() noexcept {
 unsigned phase=eh_irq_phase;
 if(phase){++eh_irq_counts[phase];if(s760_irq_depth!=2)++eh_irq_bad;}
}
void eh_irq_trigger(unsigned phase) noexcept {auto flags=__s760_irq_save();eh_irq_phase=phase;s760_test_foreground();eh_irq_phase=0;__s760_irq_restore(flags);}
}

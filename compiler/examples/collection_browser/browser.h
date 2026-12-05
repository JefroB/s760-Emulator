#ifdef __cplusplus
extern "C" {
#define COLLECTION_NX noexcept
#else
#define COLLECTION_NX
#endif
#include <s760/media.h>
int collection_ui_open(s760_media media) COLLECTION_NX;
int collection_ui_step(int movement,unsigned buttons) COLLECTION_NX;
unsigned collection_ui_phase(void) COLLECTION_NX;

#ifdef __cplusplus
}
#endif

#undef COLLECTION_NX

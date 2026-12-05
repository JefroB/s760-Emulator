#ifndef S760_DIAGNOSTIC_JOURNAL_H
#define S760_DIAGNOSTIC_JOURNAL_H
#include <s760/media.h>
/* These functions own journal sectors only. No arbitrary-sector write API. */
enum { DIAG_FORMAT=20, DIAG_FULL=21, DIAG_STATE=22 };
enum { DIAG_NONE=0, DIAG_PASS=1, DIAG_FAIL=2, DIAG_NOT_TESTED=3, DIAG_RETRY=4 };
int diag_open(s760_media media,const unsigned char *build_id);
/* Explicit full-tail integrity scan; ordinary tests use the prefix reader. */
int diag_open_checked(s760_media media,const unsigned char *build_id);
/* Start another round on the same owned media without rescanning the disk. */
int diag_next_run(void);
int diag_start(unsigned test,unsigned attempt);
int diag_complete(unsigned automatic,unsigned operator_answer,const unsigned char *payload,unsigned size);
unsigned long diag_run(void);
#endif

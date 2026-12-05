# Media and capture recovery example

Exercises protected/removed/reinserted floppy media, incomplete/error SCSI
transfers, invalid buffers and ranges, capture timeout, reset, close/reopen and
stale handles. The native host supplies only media changes. Original media are
preserved and complete exported images must remain unchanged after errors.
See [the API contract](../../targets/s760/bsp-media.md).

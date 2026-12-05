# Physical S-760 journal persistence — 2026-10-25

The focused S760SAVE test passed on the user's S-760 with the reported
GB-6-selectable patched IC15 and Gotek setup. IMG_0722 shows SAVED AND READ BACK,
SAVED RUN0001 and NEIGHBOR SECTORS UNCHANGED. IMG_0723 shows JOURNAL VALIDATED
and PRIOR RUNS0001 after the requested power cycle. The returned working image
independently validates the saved records and exact preservation.

The PC checker recovered one valid run1/test250/attempt1 with a checksummed
START in LBA2053 and PASS completion in2054. Its exact payload is
`S760 PERSISTENCE CHECK V1`. All other2878 sectors, including the program,
descriptor and both neighbors, are byte-identical to the pristine package.
The complete returned image also exactly matches the native reference export.

| Identity | SHA256 |
| --- | --- |
| Pristine S760SAVE.IMG | 18b2c9f7e5df99d3df90e5de407ef5df64ac2b8ade7455e1c9f5c071ae14af3c |
| Returned S760SAVE-tested.IMG | 9c551bc95609d8cc7131f752958a0b8afa11a167528ec9de6fd58f8cea1ce496 |

[Durable physical validation record](../condensed/validation/s760-journal-persistence-physical-2026-10-25.json)
contains original capture hashes, exact extraction and identities. Raw photos
and a byte-exact returned disk copy remain outside maintained documentation.
No source image or user USB file was changed during PC verification.

Reproduce the read-only PC check from repository root:

```powershell
python -m compiler.s760_persistence_verify --original compiler/dist/s760-journal-persistence-20261024/S760SAVE.IMG --image PATH/TO/S760SAVE-tested.IMG --json PATH/TO/new-verification.json
```

This completes tasks25.2.2 and25.2.3 and the focused physical logging prerequisite
in requirement16.8. It supports using this append-only journal on this tested
configuration. It does not close parent25.2 or the complete compiler hardware
matrix. The original integrated GB-6/MIDI workflow still needs to be rerun;
CRT BUG-264 and native pixel capture BUG-267 remain open. Original interrupt
routing/electrical timing and broader drive/ROM configurations are unqualified.

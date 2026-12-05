# BSP errors and optional board configuration

This authored program exercises unsupported RC-100 configuration, panel-only
capabilities, OP-760 absence, invalid handles/buffers/lengths/timeouts and selector
snapshot validation. The native test supplies the declared option-board straps
and checks exact guest results. No absent option is silently emulated as present.

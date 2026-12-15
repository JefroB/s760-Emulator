"""Hardware-verified Roland S-760 front-panel switch matrix constants.

Source of truth:
  - Roland S-760 Service Notes, p.18 (CN10 encoder push) & p.21 (SC0..3 x SP0..4)
  - Physical hardware qualification Panel150 (docs/hardware/systems-physical-qualification-2026-10-26.md)
  - Native MAME driver (mame-source/src/mame/roland/s760.cpp:5946-5969)

Each entry is (mame_ioport_tag, bitmask) where the bit is active-high in
s760_panel_state.rows[r] (after complementing raw active-low 0xF00A reads).
"""

# Row 0 (SC0 / :PANEL0)
COMMAND    = (":PANEL0", 0x01)
S1_DEC     = (":PANEL0", 0x02)
S2_INC     = (":PANEL0", 0x04)
RIGHT      = (":PANEL0", 0x08)
VALUE_PUSH = (":PANEL0", 0x10)

# Row 1 (SC1 / :PANEL1)
MODE       = (":PANEL1", 0x01)
EXIT       = (":PANEL1", 0x02)
UP         = (":PANEL1", 0x04)

# Row 2 (SC2 / :PANEL2)
F1         = (":PANEL2", 0x01)
F3         = (":PANEL2", 0x02)
LEFT       = (":PANEL2", 0x04)

# Row 3 (SC3 / :PANEL3)
F2         = (":PANEL3", 0x01)
SHIFT      = (":PANEL3", 0x02)
DOWN       = (":PANEL3", 0x04)

# Hardware row index helper for C11 unit tests
ROW_INDEX = {
    ":PANEL0": 0,
    ":PANEL1": 1,
    ":PANEL2": 2,
    ":PANEL3": 3,
}

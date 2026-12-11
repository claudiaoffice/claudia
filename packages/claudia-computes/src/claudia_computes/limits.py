"""The size of a sheet (like Excel's), kept apart so that the formula language can know it without knowing the model."""

MAX_ROWS = 1_048_576  # row 1048576
MAX_COLS = 16_384  # column XFD

#: How much of a sheet the web client shows (its ``VIEW_ROWS`` and ``VIEW_COLS``, kept equal by a test): what lies
#: beyond is there, but nobody can see it (D1869).
SHOWN_ROWS = 10_000
SHOWN_COLS = 702  # column ZZ

"""Cat art, and the furniture's, as text grids: one character per pixel, coloured by a palette."""

from typing import NamedTuple

SIZE = 32
CLEAR = "."

# Alpha is 0 or 255 only: the Windows window can make just one colour clear.
ORANGE_TABBY = {
    CLEAR: (0, 0, 0, 0),
    "k": (74, 44, 30, 255),  # outline
    "o": (240, 150, 60, 255),  # fur
    "d": (200, 105, 35, 255),  # stripes
    "w": (255, 240, 220, 255),  # muzzle, chest, paws
    "e": (34, 60, 44, 255),  # eyes
    "p": (245, 150, 160, 255),  # nose, inner ears
}


def mirror(frame):
    """The same frame facing the other way."""
    return tuple(row[::-1] for row in frame)


def to_rgba(frame, palette):
    """Flat RGBA bytes, rows from the top, four bytes per pixel."""
    return bytes(part for row in frame for char in row for part in palette[char])


def _with_rows(frame, rows):
    """A copy of frame with some rows replaced: {row number: new text}."""
    unknown = sorted(set(rows) - set(range(len(frame))))
    if unknown:
        raise ValueError(f"no such rows in the frame: {unknown}")
    return tuple(rows.get(number, row) for number, row in enumerate(frame))


# All art faces right; mirror() gives the left-facing version.
_STAND = (
    "................................",
    "................................",
    "................................",
    "................................",
    "................kk........kk....",
    "...............kook......kook...",
    "...............kopokkkkkkopok...",
    "...............kopoodoodoopok...",
    "...............koooodoodooook...",
    "..kk...........kooooooooooook...",
    ".kook..........koeeooooooeeok...",
    ".kddk..........koeeooooooeeok...",
    ".kook..........koooowppwooook...",
    ".kook..........kooowwwwwwoook...",
    ".kddk...........koowwkkwwook....",
    ".kookkkkkkkkkkkkkkkowwwwokk.....",
    ".koooooodooodooodoowwwwwwok.....",
    "..kooooodooodooodoowwwwwwok.....",
    "...koooodooodooodooowwwwwok.....",
    "....kooooooooooooooowwwwook.....",
    "....koooooooooooooooooooook.....",
    "....koooooooooooooooooooook.....",
    "....koooooooooooooooooooook.....",
    "....koooooooooooooooooooook.....",
    "....koooooooooooooooooooook.....",
    ".....kooooooooooooooooooook.....",
    ".....kookkkookkkkkkookkkook.....",
    ".....kook.kook....kook.kook.....",
    ".....kook.kook....kook.kook.....",
    ".....kook.kook....kook.kook.....",
    ".....kwwk.kwwk....kwwk.kwwk.....",
    ".....kkkk.kkkk....kkkk.kkkk.....",
)

_TAIL_RIGHT = {
    9: "...kk..........kooooooooooook...",
    10: "..kook.........koeeooooooeeok...",
    11: "..kddk.........koeeooooooeeok...",
    12: "..kook.........koooowppwooook...",
}
_TAIL_LEFT = {
    9: ".kk............kooooooooooook...",
    10: "kook...........koeeooooooeeok...",
    11: "kddk...........koeeooooooeeok...",
    12: "kook...........koooowppwooook...",
}
_EYES_SHUT = {
    10: ".kook..........kooooooooooook...",
    11: ".kddk..........kokkooooookkok...",
}

# Tail sways right, back, left; the eyes close on the way back.
IDLE = (
    _STAND,
    _with_rows(_STAND, _TAIL_RIGHT),
    _with_rows(_STAND, _EYES_SHUT),
    _with_rows(_STAND, _TAIL_LEFT),
)

# Rows 28 to 31 are the lower legs. The outer pair and the inner pair take
# turns: one pair on the ground sliding back, the other lifted and swinging
# forward.
WALK = (
    _with_rows(_STAND, {
        28: "......kookook....kook...kook....",
        29: "......kookwwk....kwwk...kook....",
        30: "......kwwkkkk....kkkk...kwwk....",
        31: "......kkkk..............kkkk....",
    }),
    _with_rows(_STAND, {
        28: ".....kook.kook....kook.kook.....",
        29: ".....kook.kwwk....kwwk.kook.....",
        30: ".....kwwk.kkkk....kkkk.kwwk.....",
        31: ".....kkkk..............kkkk.....",
    }),
    _with_rows(_STAND, {
        28: "....kook...kook....kookook......",
        29: "....kook...kwwk....kwwkook......",
        30: "....kwwk...kkkk....kkkkwwk......",
        31: "....kkkk..............kkkk......",
    }),
    _with_rows(_STAND, {
        28: "....kook...kook....kookook......",
        29: "....kwwk...kook....kookwwk......",
        30: "....kkkk...kwwk....kwwkkkk......",
        31: "...........kkkk....kkkk.........",
    }),
    _with_rows(_STAND, {
        28: ".....kook.kook....kook.kook.....",
        29: ".....kwwk.kook....kook.kwwk.....",
        30: ".....kkkk.kwwk....kwwk.kkkk.....",
        31: "..........kkkk....kkkk..........",
    }),
    _with_rows(_STAND, {
        28: "......kookook....kook...kook....",
        29: "......kwwkook....kook...kwwk....",
        30: "......kkkkwwk....kwwk...kkkk....",
        31: ".........kkkk....kkkk...........",
    }),
)

# A bound and not a fast walk: the two hind legs go together and the two front
# legs go together, and they reach further back and forward than a walking
# leg does. Rows 27 to 31 are the legs, from where they leave the belly's
# line; the head, the back and the tail stay as they stand, as in the walk.
# One bound in six: the hind feet down under the belly and the front ones
# tucked back; the push, with the front legs reaching; stretched out, no foot
# on the ground; down on the front feet; the body over them and the hind legs
# drawn up; the front legs left behind while the hind ones swing forward to
# come down again. It stands in the table below as "run".
RUN = (
    _with_rows(_STAND, {
        27: ".....kook.kook...kook.kook......",
        28: "......kook.kook.kook.kook.......",
        29: ".......kook.kookkwwk.kwwk.......",
        30: ".......kwwk.kwwkkkkk.kkkk.......",
        31: ".......kkkk.kkkk................",
    }),
    _with_rows(_STAND, {
        27: "....kook.kook......kook.kook....",
        28: "...kook.kook........kook.kook...",
        29: "..kook.kook.........kwwk.kwwk...",
        30: "..kwwk.kwwk.........kkkk.kkkk...",
        31: "..kkkk.kkkk.....................",
    }),
    _with_rows(_STAND, {
        27: "...kkookkkook......kookkkookk...",
        28: "..kookkkookk........kkookkkook..",
        29: ".kwwk.kwwk............kwwk.kwwk.",
        30: ".kkkk.kkkk............kkkk.kkkk.",
        31: "................................",
    }),
    _with_rows(_STAND, {
        27: "....kook.kook......kook.kook....",
        28: "...kook.kook........kook.kook...",
        29: "...kwwk.kwwk.........kook.kook..",
        30: "...kkkk.kkkk.........kwwk.kwwk..",
        31: ".....................kkkk.kkkk..",
    }),
    _with_rows(_STAND, {
        28: "......kwwk.kwwk...kook.kook.....",
        29: "......kkkk.kkkk...kook.kook.....",
        30: "..................kwwk.kwwk.....",
        31: "..................kkkk.kkkk.....",
    }),
    _with_rows(_STAND, {
        27: "......kook.kook..kook.kook......",
        28: ".......kook.kookkook.kook.......",
        29: ".......kwwk.kwwkkook.kook.......",
        30: ".......kkkk.kkkkkwwk.kwwk.......",
        31: "................kkkk.kkkk.......",
    }),
)

_SIT = (
    "................................",
    "................................",
    "................................",
    "................................",
    "................kk........kk....",
    "...............kook......kook...",
    "...............kopokkkkkkopok...",
    "...............kopoodoodoopok...",
    "...............koooodoodooook...",
    "...............kooooooooooook...",
    "...............koeeooooooeeok...",
    "...............koeeooooooeeok...",
    "...............koooowppwooook...",
    "...............kooowwwwwwoook...",
    "................koowwkkwwook....",
    ".............kkkkkkowwwwokk.....",
    "...........kkoooooowwwwwwok.....",
    "..........koooooooowwwwwwok.....",
    ".........kdddooooooowwwwwok.....",
    "........kooooooooooowwwwook.....",
    ".......kooooooooooooooooook.....",
    "......kdddooooooooooooooook.....",
    "......koooooooooooooooooook.....",
    ".....kooookkkkkoooooooooook.....",
    ".....kdddkoooookoooooookook.....",
    ".....kookoooooookoookookook.....",
    ".....koooooooooookookookook.....",
    ".....koooooooooookookookook.....",
    ".kkkkkoooooooooookookookook.....",
    "kododooooooooooookookookook.....",
    "kododoooooookwwwwkookwwkwwk.....",
    ".kkkkkkkkkkkkkkkkkkkkkkkkkk.....",
)

_SIT_TAIL_UP = {
    27: ".kk..koooooooooookookookook.....",
    28: "kodkkkoooooooooookookookook.....",
    30: ".kkodoooooookwwwwkookwwkwwk.....",
    31: "...kkkkkkkkkkkkkkkkkkkkkkkk.....",
}

# The tail tip lifts off the ground and drops again.
SIT = (_SIT, _with_rows(_SIT, _SIT_TAIL_UP))

_SLEEP = (
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................kk........kk....",
    "......kkkkkk...kook......kook...",
    "....kkooooookk.kopokkkkkkopok...",
    "...kodoodoodookkopoodoodoopok...",
    "..koodoodoodoookoooodoodooook...",
    ".kooodoodoodoookooooooooooook...",
    ".koooooooooooookooooooooooook...",
    ".koooooooooooookokkooooookkok...",
    ".koooooooooooookoooowppwooook...",
    ".koooooooooooookooowwwwwwoook...",
    ".kkkkkkkkkkkkkookoowwkkwwook....",
    ".koodoodoodookoookkowwwwokk.....",
    ".koodoodoodookoookwwwkkwwwk.....",
    "..kkkkkkkkkkkkkkkkkkkkkkkkk.....",
)

# The back rises one pixel; the head stays where it is.
_BREATHE_IN = {
    18: "......kkkkkk....kk........kk....",
    19: "....kkooooookk.kook......kook...",
    20: "...kodoodoodookkopokkkkkkopok...",
    21: "..koodoodoodoookopoodoodoopok...",
    22: ".kooodoodoodoookoooodoodooook...",
    23: ".koooooooooooookooooooooooook...",
}
# Stripe colour, not outline colour: it shows on light and on dark desktops.
_Z_SMALL = {
    13: "...........dddd.................",
    14: ".............d..................",
    15: "............d...................",
    16: "...........dddd.................",
}
_Z_MEDIUM = {
    7: "......ddddd.....................",
    8: ".........d......................",
    9: "........d.......................",
    10: ".......d........................",
    11: "......ddddd.....................",
}
_Z_LARGE = {
    0: "dddddd..........................",
    1: "....d...........................",
    2: "...d............................",
    3: "..d.............................",
    4: ".d..............................",
    5: "dddddd..........................",
}

# One breath every two frames while the "zzz" grows. The letters read
# backwards when mirrored, so sleep is meant to be shown facing right only.
SLEEP = (
    _SLEEP,
    _with_rows(_SLEEP, {**_BREATHE_IN, **_Z_SMALL}),
    _with_rows(_SLEEP, {**_Z_SMALL, **_Z_MEDIUM}),
    _with_rows(_SLEEP, {**_BREATHE_IN, **_Z_SMALL, **_Z_MEDIUM, **_Z_LARGE}),
)

# Held by the scruff, seen from the front; the legs and tail hang to the left.
_DRAGGED = (
    "................................",
    "..........kk........kk..........",
    ".........kook......kook.........",
    ".........kopokkkkkkopok.........",
    ".........kopoodoodoopok.........",
    ".........koooodoodooook.........",
    ".........kooooooooooook.........",
    ".........koeeooooooeeok.........",
    ".........koeeooooooeeok.........",
    ".........koooowppwooook.........",
    ".........kooowwwwwwoook.........",
    "..........koowwkkwwook..........",
    "...........kkowwwwokk...........",
    ".........kkoowwwwwwookk.........",
    "........koooowwwwwwooook........",
    "........kookowwwwwwokook........",
    "........kookowwwwwwokook........",
    "........kookowwwwwwokook........",
    "........kookowwwwwwokook........",
    "........kwwkowwwwwwokwwk........",
    "........kkkkowwwwwwokkkk........",
    "...........koowwwwook...........",
    "...........koowwwwookkkkk.......",
    "...........koowwwwoooooook......",
    "...........kooooooookkkook......",
    "...........kookkkkook.kook......",
    "...........kook..kook.kddk......",
    "..........kook..kook.kook.......",
    "..........kook..kook.kook.......",
    "..........kwwk..kwwk.kddk.......",
    "..........kkkk..kkkk.kook.......",
    "......................kk........",
)

_SWING_RIGHT = {
    27: "............kook..kook.kook.....",
    28: "............kook..kook.kook.....",
    29: "............kwwk..kwwk.kddk.....",
    30: "............kkkk..kkkk.kook.....",
    31: "........................kk......",
}

DRAGGED = (_DRAGGED, _with_rows(_DRAGGED, _SWING_RIGHT))

# In the air: eyes wide, legs thrown out, feet off the bottom row.
FALL = (
    _with_rows(_STAND, {
        9: "..kk...........koeeooooooeeok...",
        27: "....kook.kook......kook.kook....",
        28: "...kook.kook........kook.kook...",
        29: "..kwwk.kwwk..........kwwk.kwwk..",
        30: "..kkkk.kkkk..........kkkk.kkkk..",
        31: "................................",
    }),
    _with_rows(_STAND, {
        **_TAIL_LEFT,
        9: ".kk............koeeooooooeeok...",
        27: ".....kook.kook....kook.kook.....",
        28: "....kook.kook......kook.kook....",
        29: "....kwwk.kwwk......kwwk.kwwk....",
        30: "....kkkk.kkkk......kkkk.kkkk....",
        31: "................................",
    }),
)


def _crouched(frame, drop):
    """The standing frame moved down `drop` rows, its legs shortened to fit."""
    return (CLEAR * SIZE,) * drop + frame[:27] + frame[27 + drop:]


def _lifted(frame, lift):
    """The frame moved up `lift` rows; the rows left under it are clear."""
    return frame[lift:] + (CLEAR * SIZE,) * lift


# Hits the ground with legs folded and eyes shut, then is almost up again.
LAND = (
    _with_rows(_crouched(_STAND, 3), {13: _EYES_SHUT[10], 14: _EYES_SHUT[11]}),
    _crouched(_STAND, 1),
)

# One leap up and down on the spot, in five. The window stays where it is
# while an animation plays, so the leap is drawn inside the cat's own 32 rows,
# and here the whole cat moves, the head too; the eyes stay open all the way.
# Wound up: crouched three rows low, all four feet down. The push: a row
# higher than it stands, the hind legs stretched down to the ground and the
# front paws lifted. In the air: three rows higher than it stands, the hind
# legs trailing and the front ones reaching forward and down, no foot on the
# ground. Down on the front paws: a row higher than it stands again, the front
# legs stretched down to the ground a column ahead, the hind feet still up
# behind. The catch: crouched two rows low over the front paws where they
# came down, the hind feet under it again. It stands in the table below as
# "pounce", and a cat that has won the dot's chase plays it once.
POUNCE = (
    _crouched(_STAND, 3),
    _with_rows(_lifted(_STAND, 1), {
        27: ".....kook.kook.....kook.kook....",
        28: ".....kook.kook.....kwwk.kwwk....",
        29: ".....kook.kook.....kkkk.kkkk....",
        30: ".....kwwk.kwwk..................",
        31: ".....kkkk.kkkk..................",
    }),
    _with_rows(_lifted(_STAND, 3), {
        24: "...kkookkkook......kook.kook....",
        25: "..kookkkookk........kook.kook...",
        26: ".kwwk.kwwk...........kook.kook..",
        27: ".kkkk.kkkk...........kwwk.kwwk..",
        28: ".....................kkkk.kkkk..",
    }),
    _with_rows(_lifted(_STAND, 1), {
        26: "....kook.kook.....kook.kook.....",
        27: "...kook.kook.......kook.kook....",
        28: "...kwwk.kwwk.......kook.kook....",
        29: "...kkkk.kkkk.......kook.kook....",
        30: "...................kwwk.kwwk....",
        31: "...................kkkk.kkkk....",
    }),
    _with_rows(_crouched(_STAND, 2), {
        29: ".....kook.kook.....kook.kook....",
        30: ".....kwwk.kwwk.....kwwk.kwwk....",
        31: ".....kkkk.kkkk.....kkkk.kkkk....",
    }),
)

# The furniture's colours, apart from any coat's: every letter is a capital,
# so no grid of the cat's can hold one by mistake, and no colour is one of
# the cat's, so the cat stands out against what it lies in. Alpha is 0 or 255
# only, as for the cat, and none is the window's see-through colour
# (255, 0, 255). Every grid in PIECES below is drawn in it; nothing else
# uses it yet.
FURNITURE = {
    CLEAR: (0, 0, 0, 0),
    "K": (38, 48, 82, 255),  # outline
    "B": (92, 122, 172, 255),  # rim
    "S": (62, 88, 138, 255),  # the rim's shaded band
    "C": (204, 218, 238, 255),  # cushion
}

# The bed, seen from the front: a back rim that stands higher than a sleeping
# cat's back and ears, a cushion, and a low rim in front. It is as wide as
# the grid and stands on the bottom row. The cat's window is to be in front
# of the bed's, both the same grid at the same place, so the bed shows only
# where the cat's frame is clear: the back rim above the cat and the two
# ends beside it. It is the same from both sides, so it is never mirrored.
# It stands in PIECES below, and nothing else uses it yet.
BED = (
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "................................",
    "....KKKKKKKKKKKKKKKKKKKKKKKK....",
    "..KKBBBBBBBBBBBBBBBBBBBBBBBBKK..",
    ".KBBBBBBBBBBBBBBBBBBBBBBBBBBBBK.",
    "KBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBK",
    "KSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSK",
    "KBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBK",
    "KBBKKKKKKKKKKKKKKKKKKKKKKKKKKBBK",
    "KBBKCCCCCCCCCCCCCCCCCCCCCCCCKBBK",
    "KBBKCCCCCCCCCCCCCCCCCCCCCCCCKBBK",
    "KBBKCCCCCCCCCCCCCCCCCCCCCCCCKBBK",
    "KBBKCCCCCCCCCCCCCCCCCCCCCCCCKBBK",
    "KBBKCCCCCCCCCCCCCCCCCCCCCCCCKBBK",
    "KBBKCCCCCCCCCCCCCCCCCCCCCCCCKBBK",
    "KBBKKKKKKKKKKKKKKKKKKKKKKKKKKBBK",
    "KBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBK",
    "KSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSK",
    "KBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBK",
    "KBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBK",
    ".KBBBBBBBBBBBBBBBBBBBBBBBBBBBBK.",
    "..KKKKKKKKKKKKKKKKKKKKKKKKKKKK..",
)

# The pieces of furniture there are, by name, each with its grid. All of them
# are drawn in FURNITURE, so a piece's picture is
# to_rgba(PIECES[name], FURNITURE). A piece stands here once it is drawn.
# Apart from ANIMATIONS below, which is the cat's: a piece is one grid that
# stands still. Nothing reads it yet.
PIECES = {"bed": BED}


class Animation(NamedTuple):
    frames: tuple
    fps: float
    loops: bool


# Every speed divides 10, the app's ticks a second, so each frame shows for a
# whole number of ticks and none is shown twice as long as its neighbours.
ANIMATIONS = {
    "idle": Animation(IDLE, fps=2, loops=True),
    "walk": Animation(WALK, fps=10, loops=True),
    # For the cat that chases the dot: it plays this on a tick in which it
    # ran, and idle on one in which it stood. Ten a second is a guess until
    # it is seen on a PC: one bound takes 0.6 seconds. Five, the next speed
    # down that divides 10, would hold each frame for two ticks, and a
    # running cat covers 36 points in them.
    "run": Animation(RUN, fps=10, loops=True),
    "sit": Animation(SIT, fps=1, loops=True),
    "sleep": Animation(SLEEP, fps=1, loops=True),
    "dragged": Animation(DRAGGED, fps=5, loops=True),
    # "Fall and land" in the spec: fall loops for as long as the drop lasts,
    # land plays once when the ground is reached.
    "fall": Animation(FALL, fps=10, loops=True),
    "land": Animation(LAND, fps=10, loops=False),
    # For the cat that wins the dot's chase: when the chase's minute is over
    # it plays this where it stands, once, like the land, and then sits. Ten
    # a second, as the walk, the run, the fall and the land go: the five take
    # half a second, and that is kept short because the cat is busy for as
    # long as its win shows. A guess until it is seen on a PC.
    "pounce": Animation(POUNCE, fps=10, loops=False),
}

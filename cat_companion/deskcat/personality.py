"""The cat's personality: three traits, rolled once and kept."""

from dataclasses import dataclass

TRAITS = ("lazy", "playful", "shy")


def _trait(name, value):
    """Refused early, the way the brain refuses its numbers. The range is asked as one question that a
    nan, which fails every comparison, fails too; the infinities fail it by their size."""
    is_number = isinstance(value, (int, float)) and not isinstance(value, bool)
    if not is_number or not 0 <= value <= 1:
        raise ValueError(f"{name} must be a number from 0.0 to 1.0, not {value!r}")


@dataclass(frozen=True)
class Personality:
    """Each trait runs from 0.0 to 1.0. 0.5 is the middle: the cat as it is with no personality."""

    lazy: float
    playful: float
    shy: float

    def __post_init__(self):
        for name in TRAITS:
            _trait(name, getattr(self, name))

    @classmethod
    def roll(cls, rng):
        """A new cat. The generator is handed in, so a seed gives the same cat."""
        lazy = rng.random()
        playful = rng.random()
        shy = rng.random()
        return cls(lazy, playful, shy)

    def to_dict(self):
        """The traits by name, as they go into the save file."""
        return {name: getattr(self, name) for name in TRAITS}

    @classmethod
    def from_dict(cls, found):
        """The cat that was saved, or None; never raises for what is handed in. The three are one roll,
        so one that is missing or bad drops them all. Other keys are ignored."""
        if not isinstance(found, dict):
            return None
        try:
            return cls(*(found[name] for name in TRAITS))
        except (KeyError, ValueError):
            return None

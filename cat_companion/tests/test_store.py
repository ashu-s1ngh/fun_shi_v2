import inspect
import json
import math
import os
import random
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

from deskcat.cat import Cat
from deskcat.personality import Personality
from deskcat.store import DEFAULT_PATH, NAME_LIMIT, VERSION, State, clean_name, load, save, seconds_away
from deskcat.world import World

from .conftest import PROJECT_ROOT

NOW = datetime(2026, 11, 28, 14, 30, 15)
LATER = NOW + timedelta(hours=3)
DEFAULTS = State(first_run=NOW.date())

# A good file and the state it loads as.
GOOD = {
    "version": 1,
    "name": "Tama",
    "energy": 40,
    "x": 300,
    "y": 20,
    "first_run": "2026-01-02",
    "saved_at": "2026-11-27T09:00:00",
}
LOADED = State("Tama", 40.0, 300.0, 20.0, date(2026, 1, 2), datetime(2026, 11, 27, 9))
MISSING = object()


@pytest.fixture
def path(tmp_path):
    return tmp_path / "data" / "state.json"


def write(path, content):
    path.parent.mkdir(parents=True)
    path.write_bytes(content)


def loaded_with(path, field, value):
    """What loads from the good file with one field changed or taken out."""
    found = {**GOOD, field: value}
    if value is MISSING:
        del found[field]
    write(path, json.dumps(found).encode())
    return load(path, NOW)


def test_a_new_state_is_a_rested_mochi_in_the_middle():
    assert State() == State("Mochi", 100.0, None, 0.0, None, None)


@pytest.mark.parametrize("x", [317.25, None])
def test_every_field_comes_back_as_it_was_saved(path, x):
    state = State("Möchi 猫", 42.5, x, 12.0, date(2026, 1, 2))
    save(path, state, NOW)
    assert load(path, LATER) == State("Möchi 猫", 42.5, x, 12.0, date(2026, 1, 2), NOW)
    assert state.saved_at is None and path.read_bytes().isascii()


def test_saving_makes_the_folder_and_leaves_one_file_of_valid_json(tmp_path):
    path = tmp_path / "new" / "deeper" / "state.json"
    save(path, State("Tama"), NOW)
    save(path, State("Tama", 30.0, saved_at=NOW), LATER)
    assert os.listdir(path.parent) == ["state.json"]
    assert json.loads(path.read_text(encoding="ascii")) == {
        "version": VERSION,
        "name": "Tama",
        "energy": 30.0,
        "x": None,
        "y": 0.0,
        "first_run": "2026-11-28",
        "saved_at": "2026-11-28T17:30:15",
    }
    assert VERSION == 1


@pytest.mark.parametrize(
    "content",
    [None, b"", b"{", b'{"name": "Tama"', b"[1, 2]", b"null", b'"Tama"', b"\xff\xfe\x00", b"[" * 100_000],
)
def test_a_missing_or_broken_file_gives_the_defaults(path, content):
    if content is not None:
        write(path, content)
    assert load(path, NOW) == DEFAULTS


def test_json_nested_too_deep_for_an_older_python_gives_the_defaults(path, monkeypatch):
    def too_deep(text):
        raise RecursionError

    write(path, json.dumps(GOOD).encode())
    monkeypatch.setattr(json, "loads", too_deep)
    assert load(path, NOW) == DEFAULTS


def test_a_folder_where_the_file_should_be_gives_the_defaults(path):
    path.mkdir(parents=True)
    assert load(path, NOW) == DEFAULTS


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "utf-16"])
def test_a_file_edited_by_hand_and_saved_in_another_encoding_still_loads(path, encoding):
    write(path, json.dumps(GOOD, ensure_ascii=False).replace("Tama", "Möchi").encode(encoding))
    assert load(path, NOW) == replace(LOADED, name="Möchi")


@pytest.mark.parametrize(
    ("field", "bad", "fallback"),
    [("name", bad, "Mochi") for bad in (MISSING, None, 7, ["Tama"], "", "  \n ", "x" * 41)]
    + [("energy", bad, 100.0) for bad in (MISSING, None, "40", True, math.nan, math.inf, -math.inf)]
    + [("x", bad, None) for bad in (MISSING, None, "300", True, math.nan, math.inf, 10**400)]
    + [("y", bad, 0.0) for bad in (MISSING, None, "20", True, math.nan, math.inf, -10**400)]
    + [("first_run", bad, NOW.date()) for bad in (MISSING, None, "soon", 20260102, "2026-13-01")]
    + [("saved_at", bad, None) for bad in (MISSING, None, "yesterday", 1764300000, "2026-11-27T25:00")],
)
def test_a_field_that_is_missing_or_of_the_wrong_kind_falls_back_alone(path, field, bad, fallback):
    assert loaded_with(path, field, bad) == replace(LOADED, **{field: fallback})


@pytest.mark.parametrize(
    ("field", "raw", "kept"),
    [
        ("name", "  Tama \n", "Tama"),
        ("name", "x" * 40, "x" * 40),
        ("energy", 150, 100.0),
        ("energy", -5, 0.0),
        ("energy", 10**400, 100.0),
        ("x", -250.5, -250.5),
        ("y", -3, 0.0),
        ("version", 99, MISSING),
        ("coat", "black", MISSING),
    ],
)
def test_values_are_tidied_and_the_version_and_unknown_fields_are_not_acted_on(path, field, raw, kept):
    changes = {} if kept is MISSING else {field: kept}
    assert loaded_with(path, field, raw) == replace(LOADED, **changes)


@pytest.mark.parametrize(
    ("typed", "kept"),
    [
        ("Tama", "Tama"),
        ("  Tama \n", "Tama"),
        ("Möchi 猫 😺", "Möchi 猫 😺"),
        # One line: breaks, tabs and runs of spaces are one space each.
        ("Tama\tthe \r\n  cat", "Tama the cat"),
        ("Tama\u2028the\u00a0\u3000cat", "Tama the cat"),
        # What cannot be seen is dropped, and leaves no double space behind.
        ("Ta\x00ma\x7f", "Tama"),
        ("Tama \x1b the cat", "Tama the cat"),
        ("Ta\ud83dma", "Tama"),
        # The limit is for what is kept, not for what was typed.
        ("x" * 40, "x" * 40),
        (" " * 30 + "x" * 40 + "\n" * 30, "x" * 40),
        ("x" * 20 + "   \x00 " + "x" * 19, "x" * 20 + " " + "x" * 19),
        ("x" * 41, None),
        ("x" * 20 + " " + "x" * 20, None),
        ("", None),
        ("  \n\t ", None),
        ("\x00\x07", None),
        ("\ud800", None),
        (None, None),
        (7, None),
        (True, None),
        (b"Tama", None),
        (["Tama"], None),
    ],
)
def test_a_name_is_one_line_of_1_to_40_characters_that_can_be_seen(typed, kept):
    assert clean_name(typed) == kept and NAME_LIMIT == 40


@pytest.mark.parametrize("raw", ["Ta\nma", "Tama\x00", "  a   b ", "Tama 😺", "\x07", "x" * 41, "\ud800", 7])
def test_the_file_and_the_menu_have_the_same_rule_for_a_name(path, raw):
    assert loaded_with(path, "name", raw).name == (clean_name(raw) or "Mochi")


def test_nan_and_infinity_written_in_the_file_are_refused(path):
    write(path, b'{"name": "Tama", "energy": NaN, "x": Infinity, "y": -Infinity}')
    assert load(path, NOW) == replace(DEFAULTS, name="Tama")


def test_a_state_that_cannot_be_written_touches_nothing(path):
    with pytest.raises(ValueError):
        save(path, State(energy=math.nan), NOW)
    assert not path.parent.exists()


def disk_full(*args, **kwargs):
    raise OSError("disk full")


@pytest.mark.parametrize("broken", ["fsync", "replace"])
def test_a_save_that_fails_keeps_the_old_file_leaves_no_temp_file_and_raises(path, monkeypatch, broken):
    save(path, State("Tama", 40.0), NOW)
    before = path.read_bytes()
    monkeypatch.setattr(os, broken, disk_full)
    with pytest.raises(OSError, match="disk full"):
        save(path, State("Other", 5.0), LATER)
    assert path.read_bytes() == before
    assert os.listdir(path.parent) == ["state.json"]


def test_the_new_text_is_whole_and_on_disk_in_a_temp_file_before_it_replaces_the_old(path, monkeypatch):
    save(path, State("Tama"), NOW)
    steps, fsync, swap = [], os.fsync, os.replace

    def synced(number):
        steps.append("synced")
        fsync(number)

    def replaced(source, target):
        steps.append((Path(source), Path(target), json.loads(Path(source).read_bytes())["name"], load(path, NOW).name))
        swap(source, target)

    monkeypatch.setattr(os, "fsync", synced)
    monkeypatch.setattr(os, "replace", replaced)
    save(path, State("Other"), LATER)
    assert steps == ["synced", (path.with_name("state.json.tmp"), path, "Other", "Tama")]
    assert load(path, NOW).name == "Other"


def test_seconds_away_is_the_time_since_the_save_and_never_negative():
    assert seconds_away(State(saved_at=NOW), LATER) == 3 * 60 * 60
    assert seconds_away(State(saved_at=LATER), NOW) == 0.0
    assert seconds_away(State(), NOW) == 0.0
    assert seconds_away(State(saved_at=NOW.replace(tzinfo=timezone.utc)), LATER) == 0.0


def test_a_saved_cat_comes_back_where_and_how_it_was(path):
    bounds = (0, 1000, 500)
    old = Cat(World(bounds, 250), random.Random(0), 64)
    for _ in range(600):
        old.tick(0.1, NOW)
    save(path, State("Tama", old.energy, old.x, old.y, date(2026, 1, 2)), NOW)
    state = load(path, LATER)
    new = Cat(World(bounds, state.x, state.y), random.Random(1), state.energy)
    assert (new.x, new.y, new.energy) == (old.x, old.y, old.energy) != (250, 0, 64)
    new.catch_up(seconds_away(state, LATER))
    assert new.energy == 100


TRAITS = {"lazy": 0.31, "playful": 0.8, "shy": 0.5}


def test_a_personality_comes_back_as_it_was_saved_and_the_state_handed_in_is_not_changed(path):
    rolled = Personality.roll(random.Random(7))
    state = State("Tama", 40.0, 300.0, 20.0, date(2026, 1, 2), personality=rolled)
    before = replace(state)
    save(path, state, NOW)
    assert load(path, LATER) == replace(before, saved_at=NOW)
    assert load(path, LATER).personality == rolled != Personality.roll(random.Random(8))
    assert state == before and state.personality is rolled
    assert path.read_bytes().isascii()


def test_the_traits_are_written_by_name_and_left_out_for_a_cat_without_a_personality(path):
    save(path, State(personality=Personality(**TRAITS)), NOW)
    written = json.loads(path.read_bytes())
    assert written["traits"] == TRAITS and written["version"] == VERSION == 1
    # Saved again without one: the key is gone, not null.
    save(path, State(), NOW)
    assert "traits" not in json.loads(path.read_bytes())
    assert load(path, NOW) == replace(DEFAULTS, saved_at=NOW) and DEFAULTS.personality is None


def test_a_file_from_before_there_were_traits_loads_as_before_with_no_personality(path):
    assert "traits" not in GOOD and LOADED.personality is None
    assert loaded_with(path, "traits", MISSING) == LOADED


@pytest.mark.parametrize("more", [{}, {"coat": "black", "brave": 2}])
def test_good_traits_in_the_file_are_kept_with_every_other_field(path, more):
    assert loaded_with(path, "traits", {**TRAITS, **more}) == replace(LOADED, personality=Personality(**TRAITS))


@pytest.mark.parametrize(
    "bad",
    [None, [0.31, 0.8, 0.5], "lazy", 0.5, True, {}, {"lazy": 0.31, "playful": 0.8}]
    + [{**TRAITS, "shy": wrong} for wrong in (1.5, -0.1, math.nan, math.inf, "0.5", True, None, [0.5], 10**400)],
)
def test_bad_traits_give_no_personality_and_keep_the_other_fields(path, bad):
    assert loaded_with(path, "traits", bad) == LOADED


def test_nan_written_in_the_traits_of_the_file_is_refused_and_the_rest_is_kept(path):
    write(path, b'{"name": "Tama", "traits": {"lazy": NaN, "playful": 0.8, "shy": 0.5}}')
    assert load(path, NOW) == replace(DEFAULTS, name="Tama")


def test_the_default_path_is_inside_the_project_and_is_never_used_unasked():
    assert DEFAULT_PATH == PROJECT_ROOT / "data" / "state.json"
    for function in (load, save):
        assert inspect.signature(function).parameters["path"].default is inspect.Parameter.empty

"""Stable user ids"""

from pathlib import Path

import pytest

from mumblermapi.agent.userids import PHONE_SLOTS, SlotsFull, UserIds


def test_assign_and_persist(tmp_path: Path) -> None:
    """Ids start at 1, stay put, and survive a restart"""
    path = tmp_path / "ids.json"
    ids = UserIds(path)
    assert ids.get_or_assign("ALPHA_1---a") == 1
    assert ids.get_or_assign("ALPHA_1---b") == 2
    assert ids.get_or_assign("ALPHA_1---a") == 1
    again = UserIds(path)
    assert again.id_for("ALPHA_1---b") == 2
    assert again.name_for(1) == "ALPHA_1---a"
    assert again.get_or_assign("BRAVO_2---a") == 3
    assert again.id_for("nobody") is None
    assert again.name_for(99) is None


@pytest.mark.parametrize(
    "content",
    ['["a"]', '{"a": 0}', '{"a": "1"}', '{"a": true}', '{"a": 1, "b": 1}'],
)
def test_refuses_corrupt_store(tmp_path: Path, content: str) -> None:
    """A damaged store stops the agent instead of reshuffling ids"""
    path = tmp_path / "ids.json"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError):
        UserIds(path)


def test_names(tmp_path: Path) -> None:
    """All assignments, as a copy"""
    ids = UserIds(tmp_path / "ids.json")
    ids.get_or_assign("A---vs1")
    names = ids.names()
    names["B"] = 9
    assert ids.names() == {"A---vs1": 1}


def test_unsaved_ids_are_not_handed_out(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A full disk refuses the login; the id is not remembered for a name the file does not have"""
    path = tmp_path / "ids.json"
    ids = UserIds(path)
    ids.get_or_assign("A---a")

    def full(*args: object) -> None:
        raise OSError("no space left on device")

    with monkeypatch.context() as patch:
        patch.setattr(ids, "_save", full)
        with pytest.raises(OSError):
            ids.get_or_assign("B---b")
    assert ids.id_for("B---b") is None and ids.name_for(2) is None
    assert ids.get_or_assign("C---c") == 2 == UserIds(path).id_for("C---c")


def test_phone_slots_are_limited_per_callsign(tmp_path: Path) -> None:
    """A callsign gets PHONE_SLOTS slots outside web-; its bare name, its web- slots and other callsigns do not
    count, and the slots it has keep their ids"""
    ids = UserIds(tmp_path / "ids.json")
    phones = [ids.get_or_assign(f"A---vs{n}") for n in range(PHONE_SLOTS)]
    for name in ("A", "A---web-1", "A---web-9", "AB---vs9", "B---vs9"):
        ids.get_or_assign(name)
    with pytest.raises(SlotsFull):
        ids.get_or_assign("A---vs-new")
    assert ids.id_for("A---vs-new") is None
    assert [ids.get_or_assign(f"A---vs{n}") for n in range(PHONE_SLOTS)] == phones
    with pytest.raises(SlotsFull):
        UserIds(tmp_path / "ids.json").get_or_assign("A---VS0")

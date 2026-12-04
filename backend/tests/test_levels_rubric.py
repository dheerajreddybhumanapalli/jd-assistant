import pytest

from app.services.leveling import get_family, load_families, rubric_block


def test_rubric_has_four_families_with_four_levels() -> None:
    families = load_families()

    assert set(families) == {"engineering", "product", "design", "data"}
    assert [level.key for level in families["engineering"].levels] == ["L2", "L3", "L4", "L5"]


def test_unknown_family_raises_key_error_with_valid_keys() -> None:
    with pytest.raises(KeyError) as excinfo:
        get_family("marketing")

    assert "engineering" in str(excinfo.value)


def test_rubric_block_lists_every_level_and_expectation() -> None:
    block = rubric_block(get_family("engineering"))

    assert "L4 — Staff Software Engineer" in block
    assert "Sets technical direction for a domain" in block

import json

from htext.cli import main


def test_cli_build_without_fit_check(mini_dump, mini_creators, mini_leakage, tmp_path, capsys):
    profile = tmp_path / "profile.txt"
    profile.write_text("".join("א" * length + "\n" for length in range(12, 48)), encoding="utf-8")
    output = tmp_path / "out"
    code = main(
        [
            "pby", "build",
            "--dump", str(mini_dump),
            "--output", str(output),
            "--creators", str(mini_creators),
            "--leakage", str(mini_leakage),
            "--length-profile", str(profile),
            "--no-fit-check",
            "--max-lines-per-work", "0",
            "--no-reservations",
        ]
    )
    assert code == 0
    assert "pby_lines_il_plain_v2.txt:" in capsys.readouterr().out
    card = json.loads((output / "corpus_card.json").read_text(encoding="utf-8"))
    assert card["parameters"]["max_lines_per_work"] is None
    assert card["inputs"]["fit_check"] == {"ran": False}
    assert card["inputs"]["length_profile_source"] == str(profile)


def test_cli_build_needs_reservations_or_an_explicit_opt_out(mini_dump, tmp_path):
    import pytest

    with pytest.raises(SystemExit, match="--reserved"):
        main(["pby", "build", "--dump", str(mini_dump), "--output", str(tmp_path / "out"), "--no-fit-check"])


def test_cli_delta_build_options(mini_dump, mini_creators, mini_leakage, tmp_path):
    profile = tmp_path / "profile.txt"
    profile.write_text("".join("א" * length + "\n" for length in range(12, 48)), encoding="utf-8")
    earlier = tmp_path / "earlier.txt"
    earlier.write_text("", encoding="utf-8")
    output = tmp_path / "out"
    code = main(
        [
            "pby", "build", "--dump", str(mini_dump), "--output", str(output), "--creators", str(mini_creators),
            "--leakage", str(mini_leakage), "--length-profile", str(profile), "--no-fit-check", "--no-reservations",
            "--only-works", "2,8", "--dedup-against", str(earlier),
        ]
    )
    assert code == 0
    card = json.loads((output / "corpus_card.json").read_text(encoding="utf-8"))
    assert card["inputs"]["only_works"] == [2, 8]
    assert card["inputs"]["dedup_against"] == [{"file": "earlier.txt", "sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"}]
    assert card["inputs"]["rulings"]["later_edition_released"] == [3803, 5590, 6728, 8062]

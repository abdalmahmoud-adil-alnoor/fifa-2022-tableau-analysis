import pandas as pd
import pytest

from src.analysis import (
    create_charts,
    export_tableau_csvs,
    headline_metrics,
    load_matches,
    stage_summary,
    synthetic_xg_proxy,
    team_match_rows,
    team_summary,
    validate_matches,
)


@pytest.fixture(scope="module")
def matches():
    return load_matches()


def test_sample_shape_and_stages(matches):
    assert len(matches) == 16
    assert matches["Stage"].value_counts().to_dict() == {
        "Round of 16": 8,
        "Quarter-final": 4,
        "Semi-final": 2,
        "Third place": 1,
        "Final": 1,
    }
    assert matches["Match"].is_unique


def test_headline_metrics(matches):
    metrics = headline_metrics(matches)
    assert metrics["matches"] == 16
    assert metrics["teams"] == 16
    assert metrics["total_goals"] == 52
    assert metrics["goals_per_match"] == 3.25
    assert metrics["penalty_shootouts"] == 5
    assert metrics["clean_sheets"] == 6
    assert metrics["champion"] == "Argentina"
    assert metrics["top_team_goals"] == 10
    assert set(metrics["top_scoring_teams"].split(", ")) == {"Argentina", "France"}


def test_final_and_shootout_handling(matches):
    final = matches.loc[matches["Stage"] == "Final"].iloc[0]
    assert (final["Team A"], final["Team B"]) == ("Argentina", "France")
    assert (final["Goals A"], final["Goals B"]) == (3, 3)
    assert final["Winner"] == "Argentina"
    assert final["Decided By"] == "Penalties"


def test_stage_summary_goals(matches):
    stages = stage_summary(matches).set_index("Stage")
    assert stages.loc["Round of 16", "Goals"] == 28
    assert stages.loc["Quarter-final", "Goals"] == 10
    assert stages.loc["Semi-final", "Goals"] == 5
    assert stages.loc["Third place", "Goals"] == 3
    assert stages.loc["Final", "Goals"] == 6
    assert stages["Goals"].sum() == 52


def test_team_summary_argentina_and_morocco(matches):
    teams = team_summary(matches).set_index("Team")
    argentina = teams.loc["Argentina"]
    assert argentina["Played"] == 4
    assert argentina["Wins"] == 4
    assert argentina["Goals For"] == 10
    assert argentina["Goals Against"] == 6
    assert argentina["Goal Difference"] == 4

    morocco = teams.loc["Morocco"]
    assert morocco["Played"] == 4
    assert morocco["Wins"] == 2
    assert morocco["Goals For"] == 2
    assert morocco["Goals Against"] == 4
    assert morocco["Clean Sheets"] == 2


def test_synthetic_proxy_is_documented_formula():
    assert synthetic_xg_proxy(0) == 0.35
    assert synthetic_xg_proxy(1) == 0.97
    assert synthetic_xg_proxy(3) == 2.21
    with pytest.raises(ValueError):
        synthetic_xg_proxy(-1)


def test_tableau_team_match_rows_are_tidy(matches):
    tidy = team_match_rows(matches)
    assert len(tidy) == 32
    assert tidy.groupby("Match").size().eq(2).all()
    assert tidy["Goals For"].sum() == 52
    assert tidy["Data Note"].str.contains("illustrative only").all()


def test_validation_rejects_negative_goals(matches):
    broken = matches.copy()
    broken.loc[0, "Goals A"] = -1
    with pytest.raises(ValueError, match="Goals cannot be negative"):
        validate_matches(broken)


def test_exports_and_charts_are_created(matches, tmp_path):
    export_paths = export_tableau_csvs(matches, tmp_path / "exports")
    assert len(export_paths) == 4
    for path in export_paths:
        assert path.exists()
        assert not pd.read_csv(path).empty

    chart_paths = create_charts(matches, tmp_path / "assets")
    assert [path.name for path in chart_paths] == [
        "goals-by-stage.png",
        "synthetic-xg-proxy.png",
        "team-performance.png",
        "dashboard.png",
    ]
    for path in chart_paths:
        assert path.exists()
        assert path.stat().st_size > 10_000

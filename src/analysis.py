"""FIFA World Cup 2022 knockout sample analysis.

The input is a small, manually documented sample of the 16 knockout matches.
Scores are the regulation or extra time score. Penalty shootout goals are not
counted as match goals, and the Winner column records the team that advanced
or won the match, including wins on penalties.

The synthetic xG proxy in this project is an illustrative formula created for
dashboard practice. It is not measured expected goals and it is not official
tournament data. See synthetic_xg_proxy for the exact formula.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA = PROJECT_ROOT / "data" / "fifa-2022-knockout-sample.csv"
DEFAULT_ASSETS = PROJECT_ROOT / "assets"
DEFAULT_EXPORTS = PROJECT_ROOT / "exports"

STAGE_ORDER = [
    "Round of 16",
    "Quarter-final",
    "Semi-final",
    "Third place",
    "Final",
]

REQUIRED_COLUMNS = [
    "Match",
    "Date",
    "Stage",
    "Team A",
    "Team B",
    "Goals A",
    "Goals B",
    "Winner",
    "Decided By",
]

NAVY = "#12355B"
TEAL = "#1B998B"
GOLD = "#E9B44C"
CORAL = "#D95D39"
GREY = "#6B7280"
LIGHT = "#EEF2F5"


# %% Data loading and validation
def synthetic_xg_proxy(goals: int) -> float:
    """Return the clearly synthetic, illustrative xG-like proxy for a team.

    Formula: 0.35 + 0.62 * goals. This is a teaching placeholder so the
    Tableau workflow can be practised end to end. It must never be presented
    as measured or official expected goals.
    """
    if goals < 0:
        raise ValueError("goals cannot be negative")
    return round(0.35 + 0.62 * goals, 2)


def load_matches(path: Path | str = DEFAULT_DATA) -> pd.DataFrame:
    """Load and validate the documented knockout sample."""
    matches = pd.read_csv(path, parse_dates=["Date"])
    validate_matches(matches)
    matches = matches.copy()
    matches["Total Goals"] = matches["Goals A"] + matches["Goals B"]
    matches["Synthetic xG Proxy A"] = matches["Goals A"].map(synthetic_xg_proxy)
    matches["Synthetic xG Proxy B"] = matches["Goals B"].map(synthetic_xg_proxy)
    matches["Synthetic xG Proxy Total"] = (
        matches["Synthetic xG Proxy A"] + matches["Synthetic xG Proxy B"]
    ).round(2)
    return matches


def validate_matches(matches: pd.DataFrame) -> None:
    """Raise ValueError when the sample breaks a basic integrity rule."""
    missing = [column for column in REQUIRED_COLUMNS if column not in matches]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    if matches.empty:
        raise ValueError("The sample contains no matches")
    if matches["Match"].duplicated().any():
        raise ValueError("Match numbers must be unique")
    if (matches[["Goals A", "Goals B"]] < 0).any().any():
        raise ValueError("Goals cannot be negative")
    unknown_stages = sorted(set(matches["Stage"]) - set(STAGE_ORDER))
    if unknown_stages:
        raise ValueError(f"Unknown stages: {unknown_stages}")
    for _, row in matches.iterrows():
        if row["Winner"] not in {row["Team A"], row["Team B"]}:
            raise ValueError(f"Winner is not playing in match {row['Match']}")
        if row["Team A"] == row["Team B"]:
            raise ValueError(f"A team cannot play itself in match {row['Match']}")


# %% Summaries
def stage_summary(matches: pd.DataFrame) -> pd.DataFrame:
    """Summarise goals and the synthetic proxy by tournament stage."""
    summary = (
        matches.groupby("Stage", sort=False)
        .agg(
            Matches=("Match", "count"),
            Goals=("Total Goals", "sum"),
            **{
                "Synthetic xG Proxy": ("Synthetic xG Proxy Total", "sum"),
                "Penalty Shootouts": (
                    "Decided By",
                    lambda values: int((values == "Penalties").sum()),
                ),
            },
        )
        .reindex(STAGE_ORDER)
        .dropna(how="all")
        .reset_index()
    )
    summary["Goals per Match"] = (summary["Goals"] / summary["Matches"]).round(2)
    summary["Synthetic xG Proxy"] = summary["Synthetic xG Proxy"].round(2)
    return summary[
        [
            "Stage",
            "Matches",
            "Goals",
            "Goals per Match",
            "Synthetic xG Proxy",
            "Penalty Shootouts",
        ]
    ]


def team_match_rows(matches: pd.DataFrame) -> pd.DataFrame:
    """Return one tidy row per team per match, ready for Tableau."""
    rows: list[dict[str, object]] = []
    for _, match in matches.iterrows():
        for side, other in (("A", "B"), ("B", "A")):
            goals_for = int(match[f"Goals {side}"])
            goals_against = int(match[f"Goals {other}"])
            proxy_for = float(match[f"Synthetic xG Proxy {side}"])
            rows.append(
                {
                    "Match": int(match["Match"]),
                    "Date": match["Date"].date().isoformat(),
                    "Stage": match["Stage"],
                    "Team": match[f"Team {side}"],
                    "Opponent": match[f"Team {other}"],
                    "Goals For": goals_for,
                    "Goals Against": goals_against,
                    "Goal Difference": goals_for - goals_against,
                    "Win": int(match["Winner"] == match[f"Team {side}"]),
                    "Clean Sheet": int(goals_against == 0),
                    "Synthetic xG Proxy For": proxy_for,
                    "Synthetic xG Proxy Against": float(
                        match[f"Synthetic xG Proxy {other}"]
                    ),
                    "Goals Minus Synthetic xG Proxy": round(
                        goals_for - proxy_for, 2
                    ),
                    "Decided By": match["Decided By"],
                    "Data Note": (
                        "Documented knockout sample. Synthetic xG proxy is "
                        "illustrative only, not official expected goals."
                    ),
                }
            )
    return pd.DataFrame(rows)


def team_summary(matches: pd.DataFrame) -> pd.DataFrame:
    """Aggregate team performance across the knockout sample.

    Wins include penalty shootout wins because the Winner column records the
    team that advanced or won the match.
    """
    tidy = team_match_rows(matches)
    summary = (
        tidy.groupby("Team", as_index=False)
        .agg(
            Played=("Match", "count"),
            Wins=("Win", "sum"),
            **{
                "Goals For": ("Goals For", "sum"),
                "Goals Against": ("Goals Against", "sum"),
                "Clean Sheets": ("Clean Sheet", "sum"),
                "Synthetic xG Proxy For": ("Synthetic xG Proxy For", "sum"),
                "Synthetic xG Proxy Against": (
                    "Synthetic xG Proxy Against",
                    "sum",
                ),
            },
        )
    )
    summary["Goal Difference"] = summary["Goals For"] - summary["Goals Against"]
    summary["Goals per Match"] = (
        summary["Goals For"] / summary["Played"]
    ).round(2)
    summary["Synthetic xG Proxy For"] = summary["Synthetic xG Proxy For"].round(2)
    summary["Synthetic xG Proxy Against"] = summary[
        "Synthetic xG Proxy Against"
    ].round(2)
    summary["Goals Minus Synthetic xG Proxy"] = (
        summary["Goals For"] - summary["Synthetic xG Proxy For"]
    ).round(2)
    return summary.sort_values(
        ["Wins", "Goal Difference", "Goals For", "Team"],
        ascending=[False, False, False, True],
    ).reset_index(drop=True)


def headline_metrics(matches: pd.DataFrame) -> dict[str, object]:
    """Return the headline numbers reported in the README and dashboard."""
    teams = team_summary(matches)
    champion_row = matches.loc[matches["Stage"] == "Final", "Winner"]
    return {
        "matches": int(len(matches)),
        "teams": int(teams["Team"].nunique()),
        "total_goals": int(matches["Total Goals"].sum()),
        "goals_per_match": round(float(matches["Total Goals"].mean()), 2),
        "penalty_shootouts": int((matches["Decided By"] == "Penalties").sum()),
        "clean_sheets": int(
            (matches["Goals A"] == 0).sum() + (matches["Goals B"] == 0).sum()
        ),
        "champion": str(champion_row.iloc[0]) if len(champion_row) else "Unknown",
        "top_scoring_teams": ", ".join(
            teams.loc[teams["Goals For"] == teams["Goals For"].max(), "Team"]
        ),
        "top_team_goals": int(teams["Goals For"].max()),
        "synthetic_xg_proxy_total": round(
            float(matches["Synthetic xG Proxy Total"].sum()), 2
        ),
    }


# %% Charts
def _style_axis(axis: plt.Axes) -> None:
    axis.spines[["top", "right"]].set_visible(False)
    axis.grid(axis="x", color=LIGHT, linewidth=0.9)
    axis.set_axisbelow(True)
    axis.tick_params(colors=GREY, labelsize=9)
    for label in axis.get_yticklabels() + axis.get_xticklabels():
        label.set_color(NAVY)


def _goals_chart(axis: plt.Axes, stages: pd.DataFrame) -> None:
    colours = [NAVY, TEAL, GOLD, CORAL, "#7C4DBD"][: len(stages)]
    bars = axis.barh(stages["Stage"], stages["Goals"], color=colours, height=0.58)
    axis.invert_yaxis()
    axis.set_xlabel("Goals", color=NAVY)
    axis.set_title("Goals by stage", loc="left", color=NAVY, fontsize=13, weight="bold")
    for bar, goals, per_match in zip(
        bars, stages["Goals"], stages["Goals per Match"]
    ):
        axis.text(
            bar.get_width() + 0.4,
            bar.get_y() + bar.get_height() / 2,
            f"{int(goals)} goals, {per_match:.2f} per match",
            va="center",
            color=NAVY,
            fontsize=9,
        )
    axis.set_xlim(0, max(stages["Goals"]) * 1.42)
    _style_axis(axis)


def _synthetic_chart(axis: plt.Axes, teams: pd.DataFrame) -> None:
    top = teams.sort_values("Goals For", ascending=False).head(8).iloc[::-1]
    positions = range(len(top))
    axis.barh(
        [position + 0.19 for position in positions],
        top["Goals For"],
        height=0.36,
        color=TEAL,
        label="Actual goals in sample",
    )
    axis.barh(
        [position - 0.19 for position in positions],
        top["Synthetic xG Proxy For"],
        height=0.36,
        color=GOLD,
        label="Synthetic xG proxy, illustrative only",
    )
    axis.set_yticks(list(positions), top["Team"])
    axis.set_xlabel("Goals and synthetic proxy", color=NAVY)
    axis.set_title(
        "Goals versus synthetic xG proxy",
        loc="left",
        color=NAVY,
        fontsize=13,
        weight="bold",
    )
    axis.legend(frameon=False, fontsize=8, loc="lower right")
    axis.text(
        0.0,
        -0.14,
        "Synthetic formula only. Not measured or official expected goals.",
        transform=axis.transAxes,
        color=CORAL,
        fontsize=8.5,
        weight="bold",
    )
    _style_axis(axis)


def _team_chart(axis: plt.Axes, teams: pd.DataFrame) -> None:
    top = teams.head(10).iloc[::-1]
    colours = [TEAL if value >= 0 else CORAL for value in top["Goal Difference"]]
    bars = axis.barh(top["Team"], top["Goal Difference"], color=colours, height=0.58)
    axis.axvline(0, color=NAVY, linewidth=1)
    axis.set_xlabel("Goal difference in knockout sample", color=NAVY)
    axis.set_title(
        "Team performance: goal difference and wins",
        loc="left",
        color=NAVY,
        fontsize=13,
        weight="bold",
    )
    for bar, wins, played in zip(bars, top["Wins"], top["Played"]):
        value = bar.get_width()
        axis.text(
            value + (0.12 if value >= 0 else -0.12),
            bar.get_y() + bar.get_height() / 2,
            f"{int(value):+d}, {int(wins)} {'win' if wins == 1 else 'wins'} "
            f"in {int(played)}",
            va="center",
            ha="left" if value >= 0 else "right",
            color=NAVY,
            fontsize=8.5,
        )
    axis.set_xlim(-5.8, 8.2)
    _style_axis(axis)


def _save(fig: plt.Figure, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


def create_charts(
    matches: pd.DataFrame, assets_dir: Path | str = DEFAULT_ASSETS
) -> list[Path]:
    """Create the three analysis charts and the combined dashboard image."""
    assets = Path(assets_dir)
    stages = stage_summary(matches)
    teams = team_summary(matches)
    metrics = headline_metrics(matches)
    outputs: list[Path] = []

    fig, axis = plt.subplots(figsize=(9, 4.8))
    _goals_chart(axis, stages)
    fig.text(
        0.01,
        -0.01,
        "Documented sample of 16 knockout matches. Shootout goals excluded.",
        color=GREY,
        fontsize=8.5,
    )
    outputs.append(_save(fig, assets / "goals-by-stage.png"))

    fig, axis = plt.subplots(figsize=(9, 5.4))
    _synthetic_chart(axis, teams)
    outputs.append(_save(fig, assets / "synthetic-xg-proxy.png"))

    fig, axis = plt.subplots(figsize=(9, 5.6))
    _team_chart(axis, teams)
    outputs.append(_save(fig, assets / "team-performance.png"))

    fig = plt.figure(figsize=(14, 8.6))
    grid = fig.add_gridspec(2, 2, height_ratios=[0.52, 1.35], hspace=0.38, wspace=0.28)
    header = fig.add_subplot(grid[0, :])
    header.axis("off")
    header.text(
        0,
        0.92,
        "FIFA World Cup 2022 knockout sample dashboard",
        fontsize=21,
        weight="bold",
        color=NAVY,
        va="top",
    )
    header.text(
        0,
        0.68,
        "Documented 16 match sample for Tableau practice. "
        "Synthetic xG proxy is illustrative only, not official expected goals.",
        fontsize=11,
        color=GREY,
        va="top",
    )
    kpis = [
        ("Matches", str(metrics["matches"])),
        ("Goals", str(metrics["total_goals"])),
        ("Goals per match", f"{metrics['goals_per_match']:.2f}"),
        ("Penalty shootouts", str(metrics["penalty_shootouts"])),
        ("Champion", str(metrics["champion"])),
    ]
    for index, (label, value) in enumerate(kpis):
        x = index / len(kpis)
        header.add_patch(
            plt.Rectangle(
                (x, 0.02),
                0.185,
                0.42,
                transform=header.transAxes,
                facecolor=LIGHT,
                edgecolor="none",
            )
        )
        header.text(
            x + 0.0925,
            0.31,
            value,
            ha="center",
            va="center",
            fontsize=15,
            weight="bold",
            color=NAVY,
            transform=header.transAxes,
        )
        header.text(
            x + 0.0925,
            0.12,
            label,
            ha="center",
            va="center",
            fontsize=9,
            color=GREY,
            transform=header.transAxes,
        )

    _goals_chart(fig.add_subplot(grid[1, 0]), stages)
    _team_chart(fig.add_subplot(grid[1, 1]), teams)
    outputs.append(_save(fig, assets / "dashboard.png"))
    return outputs


# %% Exports and entry point
def export_tableau_csvs(
    matches: pd.DataFrame, exports_dir: Path | str = DEFAULT_EXPORTS
) -> list[Path]:
    """Write Tableau-ready match, team-match and team summary CSV files."""
    exports = Path(exports_dir)
    exports.mkdir(parents=True, exist_ok=True)

    match_export = matches.copy()
    match_export["Date"] = match_export["Date"].dt.date.astype(str)
    match_export["Data Note"] = (
        "Documented knockout sample. Synthetic xG proxy is illustrative only, "
        "not official expected goals."
    )
    files = {
        "tableau-ready-match-summary.csv": match_export,
        "tableau-ready-team-match.csv": team_match_rows(matches),
        "tableau-ready-team-summary.csv": team_summary(matches),
        "tableau-ready-stage-summary.csv": stage_summary(matches),
    }
    outputs: list[Path] = []
    for filename, frame in files.items():
        path = exports / filename
        frame.to_csv(path, index=False)
        outputs.append(path)
    return outputs


def run(
    data_path: Path | str = DEFAULT_DATA,
    assets_dir: Path | str = DEFAULT_ASSETS,
    exports_dir: Path | str = DEFAULT_EXPORTS,
) -> dict[str, object]:
    """Run the full analysis and return headline metrics."""
    matches = load_matches(data_path)
    chart_paths = create_charts(matches, assets_dir)
    export_paths = export_tableau_csvs(matches, exports_dir)
    metrics = headline_metrics(matches)
    print("FIFA World Cup 2022 knockout sample analysis")
    print(f"Matches: {metrics['matches']} across {metrics['teams']} teams")
    print(
        f"Goals: {metrics['total_goals']} "
        f"({metrics['goals_per_match']:.2f} per match)"
    )
    print(f"Penalty shootouts: {metrics['penalty_shootouts']}")
    print(f"Clean sheets: {metrics['clean_sheets']}")
    print(f"Champion in sample: {metrics['champion']}")
    print(
        "Top scoring teams: "
        f"{metrics['top_scoring_teams']} with {metrics['top_team_goals']} goals"
    )
    print(
        "Synthetic xG proxy total, illustrative only: "
        f"{metrics['synthetic_xg_proxy_total']:.2f}"
    )
    print("Charts:")
    for path in chart_paths:
        print(f"  {path}")
    print("Tableau-ready CSV exports:")
    for path in export_paths:
        print(f"  {path}")
    return metrics


if __name__ == "__main__":
    run()

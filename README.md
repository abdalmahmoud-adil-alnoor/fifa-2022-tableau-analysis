# FIFA World Cup 2022 Tableau Analysis

A Python and Tableau-ready analysis of a small, documented sample from the FIFA World Cup 2022 knockout stage. The project turns 16 known knockout results into validated summaries, publication-ready charts, a dashboard image, and tidy CSV exports that can be opened directly in Tableau.

![Dashboard](dashboard.png)

## Honest data note

This is not an official FIFA dataset and the project is not affiliated with FIFA. The input file is a manually documented sample of the 16 knockout matches, built from the known public results of the tournament. It covers the Round of 16, Quarter-finals, Semi-finals, Third place match, and Final.

Scores are the regulation or extra time score. Penalty shootout goals are not counted as match goals. The Winner field records the team that advanced or won the match, including the five matches decided on penalties. That is why Argentina can be recorded as the Final winner after a 3 to 3 score against France.

The xG-like measure in this project is synthetic. It is an illustrative formula created only so the full Tableau workflow can be practised, including a goals versus expected goals style view. It is not measured expected goals, it is not based on shot locations, and it must not be presented as official tournament data. Every chart and export that contains it labels it as a synthetic xG proxy.

The synthetic formula is simple and fully reproducible. For each team in each match, the proxy equals 0.35 plus 0.62 multiplied by the goals that team scored.

## Results

| Metric | Result |
| --- | --- |
| Matches in sample | 16 |
| Teams in sample | 16 |
| Total goals | 52 |
| Goals per match | 3.25 |
| Penalty shootouts | 5 of 16 matches |
| Clean sheets | 6 |
| Champion in sample | Argentina |
| Top scoring teams | Argentina and France, 10 goals each |
| Synthetic xG proxy total | 43.44, illustrative only |

### Goals by stage

| Stage | Matches | Goals | Goals per match | Penalty shootouts |
| --- | ---: | ---: | ---: | ---: |
| Round of 16 | 8 | 28 | 3.50 | 2 |
| Quarter-final | 4 | 10 | 2.50 | 2 |
| Semi-final | 2 | 5 | 2.50 | 0 |
| Third place | 1 | 3 | 3.00 | 0 |
| Final | 1 | 6 | 6.00 | 1 |

### Leading team performance

Wins include penalty shootout wins, because the Winner field records the team that advanced or won the match.

| Team | Played | Wins | Goals for | Goals against | Goal difference | Clean sheets |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Argentina | 4 | 4 | 10 | 6 | +4 | 1 |
| France | 4 | 3 | 10 | 5 | +5 | 1 |
| Croatia | 4 | 3 | 4 | 6 | -2 | 0 |
| Morocco | 4 | 2 | 2 | 4 | -2 | 2 |
| Portugal | 2 | 1 | 6 | 2 | +4 | 0 |
| Brazil | 2 | 1 | 5 | 2 | +3 | 0 |

### What the sample shows

- The knockout sample was high scoring at 3.25 goals per match, helped by the six-goal Final between Argentina and France.
- The Round of 16 produced 28 goals at 3.50 per match. Scoring then tightened to 2.50 per match in both the Quarter-finals and Semi-finals, before the Final opened up again.
- Argentina won all four of their knockout matches in the sample, including two on penalties, and shared the top scoring total with France at 10 goals.
- France finished with the best goal difference in the sample at +5, one better than Argentina, but lost the Final on penalties.
- Morocco reached the Semi-finals and played four matches while scoring only two goals. Their two clean sheets, against Spain and Portugal, explain how they advanced.
- Portugal scored six goals in two matches, and all six came in one match, the 6 to 1 win against Switzerland.
- Five of the 16 matches, just under one third, were decided by a penalty shootout.

## Charts

### Goals by stage

### Goals versus synthetic xG proxy

The gold bars are a synthetic formula for dashboard practice. They are not measured or official expected goals.

### Team performance

## Tableau-ready exports

Running the analysis writes four CSV files into the exports folder.

| File | Grain | Best use in Tableau |
| --- | --- | --- |
| exports/tableau-ready-team-match.csv | One row per team per match, 32 rows | Recommended main source for team filters, stage views, goals for and against, clean sheets, and the synthetic proxy |
| exports/tableau-ready-match-summary.csv | One row per match, 16 rows | Match list, scorelines, winners, and shootout flags |
| exports/tableau-ready-team-summary.csv | One row per team, 16 rows | Team ranking table and headline team comparison |
| exports/tableau-ready-stage-summary.csv | One row per stage, 5 rows | Stage trend and goals per match view |

Suggested Tableau build:

1. Connect Tableau to exports/tableau-ready-team-match.csv as the main data source.
2. Build a KPI sheet from Match, Goals For, Win, and Clean Sheet.
3. Build a stage sheet with Stage on rows and goals per match as the measure.
4. Build a team sheet with Team on rows, Goal Difference as bars, and Wins in the label or tooltip.
5. Build a separate synthetic proxy sheet only if the synthetic label stays visible in the title and tooltip.
6. Add Stage and Team filters, then combine the sheets into a dashboard.

## Project structure

```text
fifa-2022-tableau-analysis/
  assets/
    dashboard.png
    goals-by-stage.png
    synthetic-xg-proxy.png
    team-performance.png
  data/
    fifa-2022-knockout-sample.csv
  exports/
    tableau-ready-match-summary.csv
    tableau-ready-stage-summary.csv
    tableau-ready-team-match.csv
    tableau-ready-team-summary.csv
  notebooks/
    fifa-2022-analysis.ipynb
  src/
    analysis.py
  tests/
  LICENSE
  README.md
  requirements.txt
```

## Run it

Install the dependencies:

```bash
pip install -r requirements.txt
```

Run the full analysis. This validates the sample, prints the headline metrics, regenerates every chart in assets, and rewrites every Tableau-ready CSV in exports.

```bash
python3 src/analysis.py
```

Run the tests:

```bash
python3 -m pytest -q
```

The test suite checks the sample shape, stage counts, headline metrics, Final and shootout handling, stage and team summaries, the synthetic formula, tidy Tableau rows, validation failures, and that all charts and exports are created.

You can also open notebooks/fifa-2022-analysis.ipynb and run the cells from the project root. The script in src/analysis.py is notebook-ready as well, with cell markers separating loading, summaries, charts, and exports.

## Data dictionary for the input sample

| Field | Meaning |
| --- | --- |
| Match | Knockout match number within this sample, from 1 to 16 |
| Date | Match date in 2022 |
| Stage | Round of 16, Quarter-final, Semi-final, Third place, or Final |
| Team A and Team B | The two teams in the match |
| Goals A and Goals B | Regulation or extra time goals, excluding shootout goals |
| Winner | Team that advanced or won, including on penalties |
| Decided By | Regulation or Penalties |

## Limitations

- This is a 16 match knockout sample, not the full 64 match tournament. Group stage performance is out of scope.
- There are no shot, possession, player, or event data in the sample.
- The synthetic xG proxy is derived from goals scored, so it cannot explain chance quality. It exists only to practise the Tableau workflow honestly, with the synthetic label kept visible.
- Team wins include shootout wins. A drawn score with a shootout winner is therefore counted as a win for the advancing team.

## Licence

MIT. See LICENSE for the full text.

## Portfolio

Project page: [FIFA 2022 Tableau Analysis by Abdalmahmoud Adil Alnoor Suliman](https://abdalmahmoud-adil.pages.dev/en/projects/fifa-2022-tableau-analysis/) · [Arabic project page](https://abdalmahmoud-adil.pages.dev/ar/projects/fifa-2022-tableau-analysis/) · [Portfolio](https://abdalmahmoud-adil.pages.dev/en/)

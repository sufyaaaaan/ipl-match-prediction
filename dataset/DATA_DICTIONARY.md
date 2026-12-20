# Data dictionary - `ipl_dynamic_match_prediction.csv`

290,752 rows (one per delivery, 2007/08-2025), 40 columns, 1,198 matches. The **target** is
`target_team_won` (1 = the batting side went on to win the match). Classes are balanced (51.1 % / 48.9 %).

| Column | Type | Meaning |
|---|---|---|
| season | text | IPL season label ("2007/08", "2025") |
| venue, city | text | Ground and city (`city` has a few gaps, filled with "Unknown") |
| batting_team, bowling_team | text | Sides at the crease and in the field (19 franchises) |
| toss_winner, toss_decision | text | Who won the toss and chose to `bat` or `field` |
| over | int 0-19 | Over in progress |
| ball_number | int | Legal balls bowled so far (`over*6 + ball_in_over`) |
| batter, non_striker, bowler | text | Players involved in the delivery (**excluded** from the model: identity leakage) |
| current_score, wickets_lost | int | Innings score and wickets at that ball |
| current_run_rate | float | `score / (ball_number / 6)` |
| last_5_runs, last_5_wickets | int | Runs and wickets in the previous five balls |
| is_powerplay, is_death_over | 0/1 | over < 6, over >= 16 |
| match_phase | text | Powerplay (<6), Middle (<16), Death |
| balls_remaining_in_innings | int | `120 - ball_number` |
| partnership_proxy | float | `score / (wickets + 1)` |
| pressure_index | float | `(wickets + 1) / (current_run_rate + 1)` |
| score_per_wicket, wickets_remaining, batting_team_score_state | mixed | Redundant combinations of score and wickets (**excluded**) |
| over_progress | float | `over / 20` |
| score_velocity | float | `current_run_rate / (over + 1)` |
| boundary_pressure_proxy | float | `last_5_runs / 5` |
| wicket_pressure | int | `(wickets + 1) * last_5_wickets` |
| innings_stage | text | Powerplay (<6), Middle Overs (<15), Death Overs |
| score_wicket_ratio | float | `score / ((10 - wickets) + 1)` |
| balls_completed_percentage | float | `ball_number / 120` |
| run_rate_category | text | Low <=5, Medium <=8, High <=12, Very High |
| batter_recent_run_average, bowler_recent_wicket_rate | float | Recent form of the batter / bowler |
| team_average_match_score_state, venue_average_score_state | float | Historic averages for the team and ground |
| toss_advantage | 0/1 | The toss winner is the batting team |
| **target_team_won** | 0/1 | **Target** |

The model uses 33 of these columns (9 categorical + 24 numeric); the web form asks for only 14 raw
inputs and rebuilds the rest with `backend/features.py` (formulas verified against dataset rows).

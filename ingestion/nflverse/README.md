# nflverse data

[datasets.toml](datasets.toml) lists the datasets. Each one becomes a table in the `bronze` schema. All columns are text, except `loaded_at`.

For the meaning of each column, see the [nflverse dictionary](https://nflverse.com/dictionary/).

| Table | One row for each | Key | First season |
| --- | --- | --- | --- |
| `schedules` | Game | `game_id` | 1999 |
| `weekly_stats` | Player and game | `player_id`, `game_id` | 1999 |
| `weekly_rosters` | Player and week | `gsis_id`, `season`, `week`. Repeats before 2016. | 2002 |
| `players` | Player | `gsis_id` | |
| `draft_picks` | Draft pick | `season`, `round`, `pick` | |
| `combine` | Player at the combine | `season`, `player_name`, `pos`, `school` | |
| `snap_counts` | Player and game | `game_id`, `gsis_id` | 2012 |
| `injuries` | Player and week on the injury report | `season`, `game_type`, `week`, `team`, `gsis_id`. 2 repeats. | 2009 |
| `depth_charts` | Player and position on a depth chart | See the notes | 2001 |
| `play_by_play` | Play | `game_id`, `play_id` | 1999 |
| `participation` | Play, with the players on the field | `nflverse_game_id`, `play_id` | 2016 |
| `ftn_charting` | Play, with charting notes | `nflverse_game_id`, `nflverse_play_id` | 2022 |
| `nextgen_passing`, `nextgen_receiving`, `nextgen_rushing` | Player and week | `season`, `season_type`, `week`, `player_gsis_id` | 2016 |
| `qbr_week` | Quarterback and week | `season`, `season_type`, `game_week`, `player_id` | 2006 |
| `qbr_season` | Quarterback and season type | `season`, `season_type`, `player_id` | 2006 |
| `pfr_week_passing`, `_rushing`, `_receiving`, `_defense` | Player and game | `game_id`, `pfr_player_id` | 2018 |
| `pfr_season_passing`, `_rushing`, `_receiving`, `_defense` | Player, season, and team | `season`, `pfr_id`, and the team (`team` or `tm`) | 2018 |

## Notes

- **`depth_charts`** has two formats. Until 2024, there is one chart for each week, and the team is in `club_code`. From 2025, there are several charts for each week. They have the time in `dt` and the team in `team`.
- **`snap_counts`** uses the `snap_counts_new` files. They have one more season and the `gsis_id` of each player.
- **Numbers can have two formats.** In `participation`, `play_id` is `55` until 2022 and `55.0` from 2023. Convert it to a number before you join or compare. `injuries`, `weekly_rosters`, and `ftn_charting` also have columns that change.
- **The `pfr_season_` tables have total rows.** If a player had two teams, there is one row for each team and one row for the total, such as `2TM`. Do not add them together.
- **`play_by_play`** is the largest table, at about 4 GB.
- **Player IDs differ.** Most tables use `gsis_id`, and some call it `player_id`. The `pfr_` tables use `pfr_player_id`, and the `qbr_` tables use an ESPN ID. The `players` table connects them.

## Add a dataset

1. [Inspect the data](../../handbook.md#inspect-the-data).
2. Add the dataset to `datasets.toml`. Airflow then saves and loads it each day.
3. Add the table to this page.

# NFL Matchup Lab

A free, public site with weekly NFL matchup ranks, touchdown chances and picks. No login, no server.

- `public/` is the site. Vercel serves it as is.
- `scripts/refresh.py` rebuilds `public/data` from [nflverse](https://github.com/nflverse/nflverse-data) (Python 3, no packages).
- `scripts/props.py` estimates the chance a player reaches a common line, for the parlay builder.
- `scripts/quick.py` reads nflverse's raw NFL game files so results and player pages update soon after a game ends. nflverse's finished stats always replace them. Rankings wait for the finished stats.
- `scripts/results.py` locks each pick at kickoff and grades it later. The record is `public/data/results.json`; do not delete it.
- `.github/workflows/refresh.yml` runs the refresh every morning, Tuesday and Friday afternoon, and soon after each game window, and commits the result, which makes Vercel publish it. To run it now: Actions, Refresh NFL data, Run workflow.
- `public/data/primer.json`, `writeup.json` and `incentives.json` are kept by hand. The refresh does not touch them.
- Weather comes from [Open-Meteo](https://open-meteo.com/) (free for non-commercial use), with the National Weather Service as backup. Problems are listed in `public/data/weather_log.json`.

GitHub pauses scheduled workflows in a public repo after 60 days with no activity. If that happens in the off-season, turn it back on in the Actions tab.

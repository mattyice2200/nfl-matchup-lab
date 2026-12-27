# NFL Matchup Lab

A free, public site with weekly NFL matchup ranks, touchdown chances and picks. No login, no server.

- `public/` is the site. Vercel serves it as is.
- `scripts/refresh.py` rebuilds `public/data` from [nflverse](https://github.com/nflverse/nflverse-data) (Python 3, no packages).
- `.github/workflows/refresh.yml` runs it Tuesday, Friday and Sunday and commits the result, which makes Vercel publish it. To run it now: Actions, Refresh NFL data, Run workflow.
- `public/data/primer.json` and `writeup.json` hold the expert picks. The refresh does not touch them.

GitHub pauses scheduled workflows in a public repo after 60 days with no activity. If that happens in the off-season, turn it back on in the Actions tab.

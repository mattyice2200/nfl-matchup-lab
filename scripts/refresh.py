"""Rebuild the numbers and copy them into public/data. Leaves the site as it was if anything fails."""
import json, os, pathlib, subprocess, sys, tempfile
import results, weather
root = pathlib.Path(__file__).resolve().parent.parent
data = root / 'public' / 'data'
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run([sys.executable, str(root / 'scripts' / 'build.py')], cwd=tmp, check=True, env={**os.environ, 'WEATHER': str(data / 'weather.json')})
    files = {p.stem: json.loads(p.read_text())['rows'] for p in pathlib.Path(tmp, 'out').glob('*.json')}
act = files.pop('_actuals')
old = json.loads((data / 'info.json').read_text())[0]
if old['season'] == files['info'][0]['season'] and files['info'][0]['counted'] < old.get('counted', 0):
    sys.exit(print('the source sent older stats than the site has; nothing changed'))
log = json.loads((data / 'results.json').read_text()) if (data / 'results.json').exists() else []
files['results'] = results.update(log, files['td_players'], files['flags'], files['games'], act)
path = data / 'weather.json'
files['weather'], problems = weather.update(json.loads(path.read_text()) if path.exists() else [], files['games'])
files['weather_log'] = problems  # so a broken forecast can be seen and fixed
for name, rows in files.items():
    (data / f'{name}.json').write_text(json.dumps(rows, ensure_ascii=False, separators=(',', ':')))
print('updated', ', '.join(sorted(files)))

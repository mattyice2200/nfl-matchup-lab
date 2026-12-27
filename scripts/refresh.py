"""Rebuild the numbers and copy them into public/data. Leaves the site as it was if anything fails."""
import json, pathlib, subprocess, sys, tempfile
root = pathlib.Path(__file__).resolve().parent.parent
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run([sys.executable, str(root / 'scripts' / 'build.py')], cwd=tmp, check=True)
    files = {p.stem: json.loads(p.read_text())['rows'] for p in pathlib.Path(tmp, 'out').glob('*.json')}
for name, rows in files.items():
    (root / 'public' / 'data' / f'{name}.json').write_text(json.dumps(rows, ensure_ascii=False, separators=(',', ':')))
print('updated', ', '.join(sorted(files)))

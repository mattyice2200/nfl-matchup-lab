"""Kickoff forecast for outdoor games: Open-Meteo first, the National Weather Service if that fails."""
import json, re, urllib.parse, urllib.request
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
ET = ZoneInfo('America/New_York')
SITE = json.loads('''{"KAN00":[39.05,-94.48],"CHI98":[41.86,-87.62],"BOS00":[42.09,-71.26],"BAL00":[39.28,-76.62],"NYC01":[40.81,-74.07],"NAS00":[36.17,-86.77],"PIT00":[40.45,-80.02],"CIN00":[39.1,-84.52],"DEN00":[39.74,-105.02],"CAR00":[35.23,-80.85],"WAS00":[38.91,-76.86],"TAM00":[27.98,-82.5],"JAX00":[30.32,-81.64],"SEA00":[47.6,-122.33],"PHI00":[39.9,-75.17],"BUF00":[42.77,-78.79],"GNB00":[44.5,-88.06],"CLE00":[41.51,-81.7],"SFO01":[37.4,-121.97],"MIA00":[25.96,-80.24]}''')

def get(url):
    r = urllib.request.Request(url, headers={'User-Agent': 'nfl-matchup-lab (github.com/mattyice2200/nfl-matchup-lab)', 'Accept': 'application/json'})
    try:
        with urllib.request.urlopen(r, timeout=30) as f:
            return json.load(f)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'{e.code} {e.read()[:200].decode(errors="replace")}')

def open_meteo(lat, lon, kick):
    day = kick.strftime('%Y-%m-%d')
    q = dict(latitude=lat, longitude=lon, hourly='temperature_2m,precipitation_probability,snowfall,wind_speed_10m,wind_gusts_10m', temperature_unit='fahrenheit', wind_speed_unit='mph', timezone='America/New_York', start_date=day, end_date=(kick + timedelta(days=1)).strftime('%Y-%m-%d'))
    h = get('https://api.open-meteo.com/v1/forecast?' + urllib.parse.urlencode(q))['hourly']
    i = h['time'].index(kick.strftime('%Y-%m-%dT%H:00'))
    v = lambda k: [x for x in h[k][i:i + 4] if x is not None]
    return dict(t=round(h['temperature_2m'][i]), w=round(max(v('wind_speed_10m'))), g=round(max(v('wind_gusts_10m') or [0])), p=round(max(v('precipitation_probability') or [0])), s=round(sum(v('snowfall')), 2))

def weather_service(lat, lon, kick):
    hours = get(get(f'https://api.weather.gov/points/{lat},{lon}')['properties']['forecastHourly'])['properties']['periods']
    h = [x for x in hours if kick - timedelta(hours=1) < datetime.fromisoformat(x['startTime']) < kick + timedelta(hours=3)]
    if not h:
        raise RuntimeError('kickoff is past the end of the forecast')
    wind = max(int(n) for x in h for n in re.findall(r'\d+', x['windSpeed']))
    return dict(t=h[0]['temperature'], w=wind, g=0, p=max((x['probabilityOfPrecipitation']['value'] or 0) for x in h), s=int(any('snow' in x['shortForecast'].lower() for x in h)))

def update(old, games):
    """New forecasts for games still to come; an older forecast stays if both services fail."""
    now = datetime.now(ET)
    prev, out, log = {r['id']: r for r in old}, [], []
    for g in games:
        kick = datetime.strptime(g['sort'][:15], '%Y-%m-%d%H:%M').replace(tzinfo=ET)
        if g['outdoor'] != 'yes' or g['sid'] not in SITE:
            continue
        row = prev.get(g['id'])
        if kick > now - timedelta(hours=3):
            for name, fn in (('Open-Meteo', open_meteo), ('National Weather Service', weather_service)):
                try:
                    row = dict(id=g['id'], **fn(*SITE[g['sid']], kick), src=name, at=now.strftime('%b %-d, %-I %p') + ' ET')
                    break
                except Exception as e:
                    log.append(f"{g['id']} {name}: {type(e).__name__} {e}"[:300])
        if row:
            out.append(row)
    return out, log

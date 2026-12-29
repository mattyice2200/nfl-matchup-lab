// Loads the data files and draws each [data-draw] part of the page.
(() => {
  const FILES = ['ranks','games','flags','history','slate','info','td_players','td_check','players','injuries','results','incentives','weather','legs','primer','writeup'];
  const store = {}, calcs = {}, draws = {};
  FILES.forEach(n => store[n] = {status: 'loading', data: []});
  const data = id => {
    if (calcs[id]) {
      const c = calcs[id], g = c.inputs.map(data), bad = g.find(x => x.status !== 'ok');
      return bad ? {status: bad.status, data: null} : {status: 'ok', data: c.fn(...g.map(x => x.data))};
    }
    return store[id] || {status: 'missing', data: []};
  };
  const run = name => document.querySelectorAll(`[data-draw="${name}"]`).forEach(el => {
    if (!el.closest('[hidden]')) try { draws[name](el); } catch (e) { console.error(name, e); }
  });
  const all = () => Object.keys(draws).forEach(run);
  window.dash = {
    colors: ['var(--c1)', 'var(--c2)'], data,
    calc: (id, o) => { calcs[id] = o; },
    draw: (name, fn) => { if (fn) draws[name] = fn; if (draws[name]) run(name); },
    setLink: id => { try { history.replaceState(null, '', '#' + id); } catch {} },
  };
  new MutationObserver(all).observe(document.documentElement, {attributes: true, subtree: true, attributeFilter: ['hidden']});
  const load = () => Promise.all(FILES.map(n => fetch(`data/${n}.json`, {cache: 'no-cache'})
    .then(r => { if (!r.ok) throw Error(r.status); return r.json(); })
    .then(d => { store[n] = {status: 'ok', data: d}; })
    .catch(() => { if (store[n].status !== 'ok') store[n] = {status: 'error', data: []}; }))).then(all);
  load();
  let last = Date.now(); // reopened from the home screen: pick up new numbers
  document.addEventListener('visibilitychange', () => { if (!document.hidden && Date.now() - last > 9e5) { last = Date.now(); load(); } });
})();

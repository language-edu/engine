#!/usr/bin/env python3
"""
Test regresji silnika: buduje każdą lekcję (wersja ucznia i nauczyciela) z lokalnym silnikiem
i sprawdza w przeglądarce (Playwright, Chromium), czy wszystko działa.

  python3 tools/test.py ŹRÓDŁA... [--engine-dir test/next] [--materials materialy.tsv]

ŹRÓDŁA = pliki <slug>.src.js albo katalogi z nimi. Kolejność ma znaczenie: lekcja N dostaje
--prev z lekcji N-1 z tego samego unitu (jeśli jest na liście).

Sprawdza dla każdej strony:
  * brak błędów JavaScript (pageerror),
  * każde ćwiczenie z „Show all” → po „Check” wszystkie pola są poprawne (klucz pasuje do sprawdzania),
  * każdy przycisk „Reset” daje się kliknąć bez błędu,
  * wersja ucznia nie zawiera numerów stron ani danych nauczyciela.
Kod wyjścia 0 = wszystko w porządku, 1 = są problemy (lista na końcu).
"""
import argparse, glob, http.server, os, re, shutil, socketserver, subprocess, sys, tempfile, threading

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def sources(args):
    out = []
    for a in args:
        out += sorted(glob.glob(os.path.join(a, "*.src.js"))) if os.path.isdir(a) else [a]
    return out


def ordinal(lesson):
    """1, 2, 3 albo A, B, C (lekcje z literą); PE, RC i inne bez numeru nie mają poprzedniej lekcji"""
    if lesson.isdigit():
        return int(lesson)
    return {"A": 1, "B": 2, "C": 3, "D": 4}.get(lesson.upper())


def meta(path):
    s = open(path, encoding="utf-8").read()
    g = lambda k: (re.search(r'\b' + k + r':\s*"?([^",\n]+)"?', s) or [None, ""])[1].strip()
    return g("slug"), g("unit"), g("lesson")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src", nargs="+")
    ap.add_argument("--engine-dir", default=os.path.join(ROOT, "test", "next"))
    ap.add_argument("--materials")
    a = ap.parse_args()
    srcs = sources(a.src)
    if not srcs:
        sys.exit("No *.src.js files found.")

    site = tempfile.mkdtemp(prefix="engine-test-")
    shutil.copytree(a.engine_dir, os.path.join(site, "engine"))
    if a.materials:
        shutil.copy(a.materials, site)

    info = [(p,) + meta(p) for p in srcs]
    for i, (p, slug, unit, lesson) in enumerate(info):
        cmd = [sys.executable, os.path.join(HERE, "build.py"), p, "--out", site, "--engine", "/engine"]
        prev = [q for q, _, u, l in info if u == unit and ordinal(l) and ordinal(lesson) and ordinal(l) == ordinal(lesson) - 1]
        if prev: cmd += ["--prev", prev[0]]
        if a.materials: cmd += ["--materials", a.materials]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode:
            print("BUILD FAILED", p, r.stderr); sys.exit(1)

    os.chdir(site)
    srv = socketserver.TCPServer(("127.0.0.1", 0), type("Q", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *x: None}))
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    from playwright.sync_api import sync_playwright
    problems = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for _, slug, _, _ in info:
            for ver in ("", "-teacher"):
                name = slug + ver
                html = open(os.path.join(site, name + ".html"), encoding="utf-8").read()
                if not ver and re.search(r'\bpage:\s*"', html):
                    problems.append(f"{name}: student page contains page references")
                if not ver and "PAGE.TEACHER" in html:
                    problems.append(f"{name}: student page contains teacher data")
                pg = b.new_page(viewport={"width": 1300, "height": 900})
                errs = []
                pg.on("pageerror", lambda e, errs=errs: errs.append(str(e)))
                pg.goto(f"http://127.0.0.1:{port}/{name}.html")
                pg.wait_for_timeout(1500)
                lowres = pg.evaluate("""() => { document.querySelectorAll('.ghide').forEach(x => x.classList.remove('ghide'));
                  document.querySelectorAll('details').forEach(d => d.open = true);
                  return [...document.querySelectorAll('section.ex img')].map(i => { const r = i.getBoundingClientRect(), n = i.naturalWidth, nh = i.naturalHeight, sec = i.closest('section.ex');
                    if (r.width < 40 || !n) return null;
                    const k = /cover/.test(getComputedStyle(i).objectFit) ? Math.max(r.width / n, r.height / nh) : r.width / n;
                    return k > 1.05 ? [sec ? sec.id : '?', n, Math.round(r.width), k.toFixed(2)] : null; }).filter(Boolean); }""")
                seen_lr = set()
                for sid, n, w, k in lowres:
                    if (sid, n) in seen_lr: continue
                    seen_lr.add((sid, n)); print(f"WARN  {name}: {sid}: image {n}px wide is enlarged x{k} (shown at {w}px): blurry, ask for a sharper picture or shrink it")

                OVF = """() => { document.querySelectorAll('.ghide').forEach(x => x.classList.remove('ghide')); document.querySelectorAll('details').forEach(d => d.open = true);
                  const out = [];
                  document.querySelectorAll('section.ex').forEach(s => { const sr = s.getBoundingClientRect(); if (!sr.width) return;
                    const bad = [...s.querySelectorAll('*')].filter(e => { const r = e.getBoundingClientRect(); if (!r.width || !r.height || r.right <= sr.right + 2) return false;
                      for (let p = e.parentElement; p && p !== s; p = p.parentElement){ const o = getComputedStyle(p).overflowX; if (o === 'auto' || o === 'scroll' || o === 'hidden') return false; }
                      return getComputedStyle(e).position !== 'fixed'; });
                    if (bad.length) out.push(s.id + ': <' + bad[0].tagName.toLowerCase() + (bad[0].className ? '.' + String(bad[0].className).split(' ')[0] : '') + '> sticks out of the card by ' + Math.round(bad[0].getBoundingClientRect().right - sr.right) + 'px'); });
                  return out; }"""
                for vw in (1300, 390):
                    pg.set_viewport_size({"width": vw, "height": 900}); pg.wait_for_timeout(400)
                    for o in pg.evaluate(OVF): problems.append(f"{name}: layout overflow at {vw}px: {o}")
                # YouTube odrzuca osadzenie bez referera (błąd 153), a strony mają <meta name="referrer" content="no-referrer"> – iframe musi mieć własny referrerpolicy
                for yt in pg.evaluate("() => [...document.querySelectorAll('iframe')].filter(f => /youtube(-nocookie)?\\.com/.test(f.src)).map(f => f.getAttribute('referrerpolicy') || '')"):
                    if "origin" not in yt: problems.append(f"{name}: YouTube iframe without referrerpolicy (player error 153 on the live page; use an engine with referrerpolicy on iframes)")
                # każde ćwiczenie z nagraniem / filmem (media) musi mieć odtwarzacz na stronie (część typów sama go nie wstawia)
                for x in pg.evaluate("() => [].concat(PAGE.EXERCISES, (PAGE.TEACHER || {}).book || [], (PAGE.TEACHER || {}).extra || []).filter(e => e && e.media && document.getElementById('ex-' + e.id) && !document.getElementById('ex-' + e.id).querySelector('.media')).map(e => e.id + ' (' + e.type + ')')"):
                    problems.append(f"{name}: no player for media in {x}")
                pg.set_viewport_size({"width": 1300, "height": 900}); pg.wait_for_timeout(300)
                res = pg.evaluate("""() => {
                  document.querySelectorAll('.ghide').forEach(x => x.classList.remove('ghide'));
                  const out = [];
                  document.querySelectorAll('section.ex').forEach(s => {
                    const btn = t => [...s.querySelectorAll('button')].find(b => b.textContent.includes(t));
                    const all = btn('Show all'), chk = btn('Check');
                    if (all && chk){
                      all.click(); chk.click();
                      const bad = [...s.querySelectorAll('.st-bad, li.bad, .bad')].length;
                      if (bad) out.push(s.id + ': ' + bad + ' field(s) wrong after Show all + Check');
                    }
                    [...s.querySelectorAll('button')].filter(b => /Reset/.test(b.textContent)).forEach(b => b.click());
                  });
                  return [document.querySelectorAll('section.ex').length, out];
                }""")
                pg.wait_for_timeout(300)
                n, bad = res
                has_ra = pg.evaluate("() => [...document.querySelectorAll('.ttools button')].some(b => b.textContent.includes('Reset all'))")
                if ver and not has_ra: bad.append("teacher page lacks the 'Reset all' button")
                if not ver and has_ra: bad.append("student page has the 'Reset all' button")
                if ver and has_ra:
                    left = pg.evaluate("""() => {
                      document.querySelectorAll('section.ex').forEach(s => { const a = [...s.querySelectorAll('button')].find(b => b.textContent.includes('Show all')); if (a) a.click(); });
                      const ra = [...document.querySelectorAll('.ttools button')].find(b => b.textContent.includes('Reset all'));
                      ra.click(); ra.click();
                      return [...document.querySelectorAll("section.ex input[type=text]")].filter(i => i.value).length;
                    }""")
                    pg.wait_for_timeout(300)
                    if left: bad.append(f"{left} text field(s) still filled after 'Reset all'")
                if ver:   # telefon: po „Show all” żadna odpowiedź nie może być ucięta (luka dopasowana do odpowiedzi)
                    pg.set_viewport_size({"width": 390, "height": 800})
                    pg.evaluate("""() => { document.querySelectorAll('details').forEach(d => d.open = true);
                      document.querySelectorAll('.ghide').forEach(x => x.classList.remove('ghide'));
                      document.querySelectorAll('section.ex').forEach(s => { const a = [...s.querySelectorAll('button')].find(b => b.textContent.includes('Show all')); if (a) a.click(); }); }""")
                    pg.wait_for_timeout(600)
                    cut = pg.evaluate("""() => [...document.querySelectorAll('section.ex input[type=text], section.ex textarea.gap')].filter(i => i.clientWidth && !i.dataset.clip && (i.scrollWidth > i.clientWidth + 1 || i.scrollHeight > i.clientHeight + 1)).map(i => (i.closest('section.ex') || {}).id + ': ' + i.value.slice(0, 40))""")
                    bad += [f"answer cut off on a phone after Show all: {c}" for c in cut]
                problems += [f"{name}: {x}" for x in bad]
                problems += [f"{name}: JS error: {e}" for e in errs]
                print(f"{'OK ' if not bad and not errs else 'ERR'} {name}: {n} cards")
                pg.close()
        b.close()
    srv.shutdown()
    shutil.rmtree(site, ignore_errors=True)
    if problems:
        print("\nProblems:"); [print(" -", p) for p in problems]; sys.exit(1)
    print("\nAll good.")


if __name__ == "__main__":
    main()

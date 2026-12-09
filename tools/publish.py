#!/usr/bin/env python3
"""
Publikacja jednej lekcji jedną komendą: build -> test regresji -> szyfrowanie -> kontrola -> linki.

  python3 tools/publish.py series.json lessons/i-love-shopping.src.js [--out OUT] [--no-test]

Hasła i token bazy TYLKO ze zmiennych środowiskowych (nigdy w pliku, nigdy w repozytorium):
  PUBLISH_STUDENT_PASS   hasło uczniowskie serii
  PUBLISH_TEACHER_PASS   hasło nauczycielskie
  PUBLISH_DB_TOKEN       token Apps Script (opcjonalny, gdy db_url jest pusty)

Do OUT trafiają wyłącznie zaszyfrowane strony (to jest katalog do wgrania do repozytorium serii).
Linki z hasłami zapisuje do <OUT>.links.tsv obok katalogu, NIE do OUT. Niczego nie wgrywa na GitHub:
wgranie (git push) robisz po sprawdzeniu, zgodnie z zasadą „zapytaj o termin przed publikacją”.
"""
import argparse, glob, json, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LEFT = {"A": 1, "B": 2, "C": 3, "D": 4}


def die(msg):
    sys.exit("BŁĄD: " + msg)


def meta(path):
    s = open(path, encoding="utf-8").read().split("/* ===== TEACHER ONLY ===== */")[0]
    g = lambda k: (re.search(r'\b' + k + r':\s*"?([^",\n]+)"?', s) or [None, ""])[1].strip()
    return g("slug"), g("unit"), g("lesson")


def ordinal(lesson):
    """1, 2, 3 albo A, B, C; PE, RC i inne bez numeru (None) nie mają poprzedniej lekcji"""
    if lesson.isdigit():
        return int(lesson)
    return LEFT.get(lesson.upper())


def find_prev(src, sources_dir):
    _, unit, lesson = meta(src)
    n = ordinal(lesson)
    if not n or n < 2 or not sources_dir or not os.path.isdir(sources_dir):
        return None
    for p in sorted(glob.glob(os.path.join(sources_dir, "*.src.js"))):
        _, u, l = meta(p)
        if u == unit and ordinal(l) == n - 1:
            return p
    return None


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode:
        die(" ".join(os.path.basename(c) for c in cmd[:3]) + " zakończyło się błędem:\n" + (r.stderr or r.stdout)[-1500:])
    return r.stdout


def student_suffix(pw, salt, base):
    """ciąg #staticrypt_pwd=…&remember_me liczony z hasła i soli (tak samo jak w linkach z encrypt.sh)"""
    tmp = tempfile.mkdtemp()
    d = os.path.join(tmp, "x.html")
    open(d, "w").write("<!DOCTYPE html><html><body>x</body></html>")
    out = run(["bash", os.path.join(HERE, "encrypt.sh"), "student", pw, salt, base, os.path.join(tmp, "o"), d])
    m = re.search(r'(#staticrypt_pwd=[^\s]+)', out)
    shutil.rmtree(tmp, ignore_errors=True)
    if not m:
        die("nie udało się policzyć ciągu hasła uczniowskiego (czy działa npm / staticrypt?)")
    return m.group(1)


def check_output(out, slug, forbidden):
    """nic niezaszyfrowanego i nic z nazwą serii nie może trafić do repozytorium"""
    bad = []
    for name in os.listdir(out):
        p = os.path.join(out, name)
        txt = open(p, encoding="utf-8", errors="ignore").read()
        low = (name + " " + txt).lower()
        for marker in ("data-ans", "PAGE.EXERCISES", "PAGE = {", "TEACHER ONLY"):
            if marker.lower() in txt.lower():
                bad.append(f"{name}: wygląda na niezaszyfrowany (znaleziono „{marker}”)")
        if "staticrypt" not in low:
            bad.append(f"{name}: brak śladu StatiCrypt")
        for w in forbidden:
            if w.lower() in low:
                bad.append(f"{name}: zawiera zakazane słowo „{w}”")
    if bad:
        die("kontrola wyniku nie przeszła:\n - " + "\n - ".join(bad))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("src")
    ap.add_argument("--out", default="out")
    ap.add_argument("--no-test", action="store_true")
    a = ap.parse_args()

    cfg = json.load(open(a.config, encoding="utf-8"))
    sp, tp = os.environ.get("PUBLISH_STUDENT_PASS"), os.environ.get("PUBLISH_TEACHER_PASS")
    if not sp or not tp:
        die("ustaw PUBLISH_STUDENT_PASS i PUBLISH_TEACHER_PASS (hasła nie są w pliku konfiguracji)")
    token = os.environ.get("PUBLISH_DB_TOKEN", "")
    if cfg.get("db_url") and not token:
        die("db_url jest ustawiony, ale brak PUBLISH_DB_TOKEN")
    base, salt = cfg["base_url"].rstrip("/"), cfg["salt"]
    if "WSTAW" in salt:
        die("uzupełnij sól w pliku konfiguracji")
    slug, unit, lesson = meta(a.src)
    if not slug:
        die("brak slug w źródle")
    for w in cfg.get("forbidden", []):
        if w.lower() in slug.lower():
            die(f"slug zawiera zakazane słowo „{w}”")

    base_dir = os.path.dirname(os.path.abspath(a.config))
    src_dir = os.path.join(base_dir, cfg.get("sources_dir", ""))
    prev = find_prev(a.src, src_dir)
    mat = os.path.join(base_dir, cfg["materials"]) if cfg.get("materials") else None
    engine_url = cfg["engine_url"].rstrip("/") + "/" + cfg.get("engine_version", "v1")

    if not a.no_test:
        t = [sys.executable, os.path.join(HERE, "test.py")] + ([prev] if prev else []) + [a.src,
             "--engine-dir", os.path.join(ROOT, cfg.get("engine_version", "v1"))]
        if mat and os.path.exists(mat):
            t += ["--materials", mat]
        print("1/4 test regresji…"); print(run(t).strip().splitlines()[-1])
    else:
        print("1/4 test regresji pominięty (--no-test)")

    work = tempfile.mkdtemp(prefix="publish-")
    suffix = student_suffix(sp, salt, base)
    b = [sys.executable, os.path.join(HERE, "build.py"), a.src, "--out", work, "--engine", engine_url,
         "--base-url", base, "--student-suffix", suffix]
    if prev: b += ["--prev", prev]
    if mat and os.path.exists(mat): b += ["--materials", mat]
    if cfg.get("db_url"): b += ["--db-url", cfg["db_url"], "--db-token", token, "--db-sheet", cfg.get("db_sheet", "")]
    print("2/4 budowanie" + (f" (poprzednia lekcja: {os.path.basename(prev)})" if prev else "") + "…"); run(b)

    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    print("3/4 szyfrowanie…")
    enc = os.path.join(HERE, "encrypt.sh")
    s_line = run(["bash", enc, "student", sp, salt, base, out, os.path.join(work, slug + ".html")]).strip()
    t_line = run(["bash", enc, "teacher", tp, salt, base, out, os.path.join(work, slug + "-teacher.html")]).strip()
    check_output(out, slug, cfg.get("forbidden", []))
    shutil.rmtree(work, ignore_errors=True)

    # linki: nazwa, link bez hasła, link z hasłem
    rows = []
    for line in (s_line, t_line):
        name, plain, withpw = (line.split("\t") + ["", "", ""])[:3]
        rows.append((name, plain, withpw))
    links = out.rstrip("/") + ".links.tsv"
    open(links, "w").write("plik\tlink bez hasła\tlink z hasłem\n" + "\n".join("\t".join(r) for r in rows) + "\n")
    print("4/4 kontrola wyniku: OK (zaszyfrowane, bez zakazanych słów)")
    print(f"\nGotowe pliki do repozytorium: {out}\n  " + "\n  ".join(os.listdir(out)))
    print(f"Linki z hasłami (NIE do repozytorium): {links}")
    print(f"Wiersz do arkusza linków: {cfg['series']}, unit {unit}, lesson {lesson}, slug {slug}")


if __name__ == "__main__":
    main()

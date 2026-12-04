#!/usr/bin/env python3
"""fetch_suno_help.py — help.suno.com 공식 도움말 수집(LEO 10-19 «수노가이드 조차 학습 안 한 거네» · encore 130359).
카테고리를 따라 글 id 를 모으고 글마다 제목·Edited 날짜·본문 텍스트를 data/suno_docs/help/{id}.json 에 저장, index.json 생성.
사용: .venv/bin/python scripts/fetch_suno_help.py
"""
import html, json, re, subprocess, time
from pathlib import Path
OUT = Path(__file__).resolve().parent.parent / "data/suno_docs/help"
BASE = "https://help.suno.com"
ROOTS = ["/en/categories/550017-making-music", "/en/categories/1708865-studio", "/en/categories/594561-mobile-app",
         "/en/categories/1730369-hooks", "/en/categories/550145-rights-ownership"]

def get(path):
    r = subprocess.run(["curl", "-sL", "-A", "Mozilla/5.0", "--max-time", "30", BASE + path], capture_output=True)
    return r.stdout.decode("utf-8", "ignore")

def text(h):
    m = re.search(r"<article.*?</article>", h, re.S)
    s = m.group(0) if m else h
    s = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", s, flags=re.S)
    s = re.sub(r"<(br|/p|/li|/h\d|/div)[^>]*>", "\n", s)
    s = html.unescape(re.sub(r"<[^>]+>", "", s))
    return re.sub(r"\n\s*\n+", "\n", s).strip()

def home_categories():
    """도움말 첫 화면(/en/)이 거는 최상위 카테고리 — ROOTS 고정 목록만 쓰면 새로 생긴 칸(12-04 실측: Managing Your Music·
    Community Resources·Accounts & Billing·Suno MCP·Creating Visuals)을 영영 못 본다."""
    h = get("/en/")
    return sorted(set(re.findall(r'href="(?:https://help\.suno\.com)?(/en/categories/[0-9][^"#?]*)"', h)))


def fetch_article(a):
    """글 1편. 오류 쪽(«Something went wrong» · Edited 없음)이면 1번 더 — 그래도면 None(보관본을 덮지 않음)."""
    for i in range(2):
        h = get(f"/en/articles/{a}"); time.sleep(0.5 + 2 * i)
        t = text(h)
        title = html.unescape((re.search(r"<title>(.*?)</title>", h, re.S) or [None, ""])[1]).split("|")[0].strip()
        ed = re.search(r"Edited\s*\n?\s*([A-Z][a-z]+day, [A-Z][a-z]+ \d{1,2} \d{4})", t)
        if ed and "Something went wrong" not in title:
            return title, ed.group(1), t
    return None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    known = {p.stem for p in OUT.glob("*.json") if p.stem != "index"}  # 전에 받은 글 id(목록 밖으로 빠져도 따라감)
    cats, seen_c, arts = list(dict.fromkeys(ROOTS + home_categories())), set(), {}
    while cats:
        c = cats.pop(0)
        if c in seen_c: continue
        seen_c.add(c); h = get(c); time.sleep(0.5)
        for sc in re.findall(r'href="(?:https://help\.suno\.com)?(/en/categories/[0-9][^"#?]*)"', h):
            if sc not in seen_c: cats.append(sc)
        for a in re.findall(r'href="(?:https://help\.suno\.com)?/en/articles/(\d+)', h):
            arts.setdefault(a, c)
    for a in sorted(known - set(arts)):  # 카테고리에서 안 보이는 옛 글 = 직접 받아 봄(살아 있으면 orphan · 죽었으면 빠짐)
        arts[a] = "(목록 밖 · 직접)"
    idx, failed = [], []
    for a, c in sorted(arts.items()):
        got = fetch_article(a)
        if got is None:
            if a in known and c != "(목록 밖 · 직접)":  # 목록엔 있는데 오늘 못 받음 = 보관본 유지 · 실패 표시(Edited 비교에서 뺌)
                old = json.loads((OUT / f"{a}.json").read_text())
                idx.append({k: old.get(k) for k in ("id", "url", "category", "title", "edited")}
                           | {"chars": len(old.get("text", "")), "fetch_failed": True})
                failed.append(a)
            continue  # 목록 밖 ∧ 못 받음 = 정말 사라진 글(파일은 그대로 둠 · 지우지 않음)
        title, ed, t = got
        rec = {"id": a, "url": f"{BASE}/en/articles/{a}", "category": c, "title": title, "edited": ed, "text": t}
        (OUT / f"{a}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1))
        idx.append({k: rec[k] for k in ("id", "url", "category", "title", "edited")} | {"chars": len(t)}
                   | ({"orphan": True} if c == "(목록 밖 · 직접)" else {}))
    (OUT / "index.json").write_text(json.dumps(idx, ensure_ascii=False, indent=1))
    print("categories", len(seen_c), "articles", len(idx), "orphan", sum(1 for x in idx if x.get("orphan")),
          "fetch_failed", failed)

if __name__ == "__main__":
    main()


def fetch_pages(kind, slugs):
    """suno.com 릴리스 노트·블로그 본문 수집(10-19 ② 학습) — data/suno_docs/{kind}/{slug}.json"""
    out = OUT.parent / kind; out.mkdir(parents=True, exist_ok=True)
    for s in slugs:
        r = subprocess.run(["curl", "-sL", "-A", "Mozilla/5.0", "--max-time", "30", f"https://suno.com/{kind}/{s}"], capture_output=True)
        h = r.stdout.decode("utf-8", "ignore"); time.sleep(0.5)
        t = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", h, flags=re.S)
        t = re.sub(r"<(br|/p|/li|/h\d|/div)[^>]*>", "\n", t)
        t = re.sub(r"\n\s*\n+", "\n", html.unescape(re.sub(r"<[^>]+>", "", t))).strip()
        title = html.unescape((re.search(r"<title>(.*?)</title>", h, re.S) or [None, ""])[1]).strip()
        (out / f"{s}.json").write_text(json.dumps({"slug": s, "url": f"https://suno.com/{kind}/{s}", "title": title, "text": t}, ensure_ascii=False, indent=1))

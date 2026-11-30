#!/usr/bin/env python3
"""weekly_chart_apple_v1.py — 주간 차트 장르·결 표(Apple Music KR 공식 RSS · encore 194359). 네트워크 0(스냅숏 tsv 만 읽음).
결 = ①Apple 공개 장르로 바로 나오는 것 → ②아래 JUDGE(판단 · 가수 단위) → 없으면 «모름». 저장된 멜론 표(새 조회 0)는 점검용으로 대조만(결 안 바꿈).
사용: weekly_chart_apple_v1.py <tsv> <라벨> [지난 json]
"""
import collections, json, re, sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
D = REPO / "data/weekly_chart"
MD = Path.home() / "agent-comm-sunolanguage/projects/sunolanguage/exchange/weekly_chart"
ORDER = ["시즌(홀리데이)", "걸그룹 댄스", "보이그룹", "밴드·싱어송라이터", "발라드", "힙합", "그 밖", "모름"]
GIRL = "아일릿 리센느 베스티 Hearts2Hearts 아이브 aespa 키키 뉴진스 NMIXX".split()
BOY = ["코르티스", "투모로우바이투게더", "GOT7", "EXO", "에이티즈", "엔하이픈", "NCT DREAM", "NCT WISH", "BIGBANG"]
JUDGE = {a: "걸그룹 댄스" for a in GIRL} | {a: "보이그룹" for a in BOY} | {
    "A2O & A2O LITE": "그 밖", "ALLDAY PROJECT": "그 밖", "최예나": "그 밖", "헤이즈": "그 밖", "Crush": "그 밖",
    "팀": "발라드", "성시경": "발라드", "정승환": "발라드", "이무진": "발라드", "카더가든": "발라드",
    "최유리": "밴드·싱어송라이터", "리도어": "밴드·싱어송라이터", "Nerd Connection": "밴드·싱어송라이터",
    "에픽하이": "힙합", "김하온": "힙합", "BIG Naughty": "힙합",
    "ADÉLA": "그 밖", "Ariana Grande": "그 밖", "백 넘버": "그 밖"}


def melon_cache():
    """저장된 멜론 표의 (제목) → (가수, 유형, 장르). 제목·가수 모두 겹칠 때만 씀."""
    out = {}
    for f in sorted(D.glob("melon_2*.json")):
        for r in json.loads(f.read_text())["melon"]:
            out[key(r["title"])] = r
    return out


def key(t):
    return re.sub(r"[^0-9a-z가-힣]", "", re.sub(r"\(.*?\)", "", t).lower().replace("′", "").replace("'", ""))


def classify(r):
    g = set(r["genres"])
    if "홀리데이" in g:
        return "시즌(홀리데이)", "Apple 장르"
    if "힙합/랩" in g:
        return "힙합", "Apple 장르"
    if g & {"록", "얼터너티브", "싱어송라이터"}:
        return "밴드·싱어송라이터", "Apple 장르"
    if r["artist"] in JUDGE:
        return JUDGE[r["artist"]], "판단"
    return "모름", "—"


def main():
    tsv, label = Path(sys.argv[1]), sys.argv[2]
    L = tsv.read_text().splitlines()
    rows = []
    for l in L[2:]:
        rk, t, a, g, rel = l.split("\t")
        rows.append({"rank": int(rk), "title": t, "artist": a, "genres": g.split("|"), "release": rel})
    assert [r["rank"] for r in rows] == list(range(1, 101)), len(rows)
    for r in rows:
        r["결"], r["근거"] = classify(r)
    cut = label.split("_")[-1]
    from datetime import date, timedelta
    y = date(int(cut[:4]), int(cut[4:6]), int(cut[6:]))
    new = [r for r in rows if date.fromisoformat(r["release"]) >= y - timedelta(days=30)]
    prev = json.loads(Path(sys.argv[3]).read_text()) if len(sys.argv) > 3 else None

    def cnt(rs):
        c = collections.Counter(r["결"] for r in rs)
        return " · ".join(f"{k} {c[k]}" for k in ORDER)

    def arts(rs):
        c = collections.Counter(k for k, _ in {(r["결"], r["artist"]) for r in rs})
        return " · ".join(f"{k} {c[k]}" for k in ORDER)

    # 저장된 멜론 표와 같은 곡의 결이 다른 것(점검용 · 결 안 바꿈)
    mc = melon_cache()
    dif = [(r["rank"], r["title"], r["artist"], r["결"], mc[key(r["title"])]["gyeol"], mc[key(r["title"])]["artist"]) for r in rows if key(r["title"]) in mc]
    gc = collections.Counter(next((x for x in r["genres"] if x != "음악"), "(없음)") for r in rows)
    has = collections.Counter(x for r in rows for x in set(r["genres"]) if x != "음악")
    ev = collections.Counter(r["근거"] for r in rows)
    ac = collections.Counter(r["artist"] for r in rows)
    out = [f"# 주간 차트 장르·결 표 — {label} (Apple Music KR)", "",
           f"- 재료: `agent-comm:{str(tsv).split('agent-comm-sunolanguage/')[-1]}` · {L[0].lstrip('# ')}",
           "- **출처 = Apple Music KR 공식 RSS · 멜론 아님(청취층 다름)** · 순위 비교는 Apple 끼리만",
           "- ⛔오디오·가사 0 · 멜론 조회 0 · 실명은 이 내부 표에만",
           "- **결 붙인 법**(먼저 걸리는 것): ①Apple 장르 칸 — 홀리데이 → 시즌 / 힙합·랩 → 힙합 / 록·얼터너티브·싱어송라이터 → 밴드·싱어송라이터 ②**판단** = 장르 칸이 «K-Pop·팝» 뿐이라 안 나오는 것(걸그룹·보이그룹·발라드 등)을 가수 이름 보고 내가 붙임(빌더 JUDGE 표 · 듣지 않음 · 곡 결이 아니라 가수 단위) ③모르는 가수 = 모름",
           f"- 근거 몫: " + " · ".join(f"{k} {v}" for k, v in ev.most_common()),
           "- **«센 결» 같은 소리 결은 안 붙임** — 글 재료에 없고 듣지 않았음",
           f"- 점검: 저장된 멜론 표(11-01·05·08)와 겹치는 곡 {len(dif)} 중 결 같음 {sum(d[3] == d[4] for d in dif)} · 다름 = " + (" · ".join(f"{d[0]}위 Apple {d[3]} / 멜론 {d[4]}" for d in dif if d[3] != d[4]) or "0") + " (결 안 바꿈 · 멜론 때 쓴 같은 가수 지식이라 독립 확인은 아님)",
           "- ⚠ 11-08 멜론 표와 비교 안 함(차트가 다름) · 첫 Apple 판 = 12-06 부터 비교", ""]
    out += [f"- top100 곡: {cnt(rows)}", f"- top50 곡: {cnt(rows[:50])}", f"- top10 곡: {cnt(rows[:10])}",
            f"- top100 **가수 수**: {arts(rows)}",
            f"- 최근 30일 발매 {len(new)}곡: {cnt(new)} (순위 " + "·".join(str(r['rank']) for r in new) + ")",
            f"- 한 가수 최다: " + " · ".join(f"{a} {n}" for a, n in ac.most_common(6)),
            f"- Apple 장르 칸(곡이 가진 것 모두 · 겹침 · «음악» 뺌): " + " · ".join(f"{k} {v}" for k, v in has.most_common()),
            f"- Apple 첫 장르(«음악» 뺀 첫 칸): " + " · ".join(f"{k} {v}" for k, v in gc.most_common()), ""]
    if prev:
        a, b = {(r["title"], r["artist"]) for r in prev["rows"]}, rows
        pc, nc = collections.Counter(r["결"] for r in prev["rows"]), collections.Counter(r["결"] for r in rows)
        out += ["**지난 Apple 표 비교**: " + " · ".join(f"{k} {nc[k]-pc[k]:+d}" for k in ORDER if nc[k] != pc[k]) +
                f" · 새로 든 곡 {sum((r['title'], r['artist']) not in a for r in b)}", ""]
    out += ["| 순위 | 제목 | 가수 | Apple 장르 | 결 | 근거 | 발매일 |", "|---|---|---|---|---|---|---|"]
    out += [f"| {r['rank']} | {r['title']} | {r['artist']} | {', '.join(x for x in r['genres'] if x != '음악') or '(음악 뿐)'} | {r['결']} | {r['근거']} | {r['release']} |" for r in rows]
    (MD / f"{label}.md").write_text("\n".join(out) + "\n")
    (D / f"{label}.json").write_text(json.dumps({"label": label, "source": L[0], "rows": rows}, ensure_ascii=False, indent=1))
    print("\n".join(out[4:18]))
    print("모름:", [(r["rank"], r["title"], r["artist"]) for r in rows if r["결"] == "모름"])
    print("겹침", len(dif)); print([d for d in dif if d[3] != d[4]])
    print("가수 확인용", [(d[2], d[5]) for d in dif])


if __name__ == "__main__":
    main()

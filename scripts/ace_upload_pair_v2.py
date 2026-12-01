#!/usr/bin/env python3
"""ace_upload_pair_v2.py — ACE 업로드 글(브라켓·style) ↔ 3070 설계 meta 짝(0cr · 생성 0 · 결정적).
사용: ace_upload_pair_v2.py <meta 폴더> → stdout JSON. 재료 = agent-comm sunomusic upload_rewrites_20261128_{mix10v3,form4cd}.json
구간 맞춤 = 이름 차례 LCS(difflib · 이름 정규화). 드럼 빠짐 설계 = 앞 구간엔 kick·snare 둘 다 켜짐 ∧ 이 구간엔 둘 다 꺼짐.
드럼 빠짐 글 = 그 구간 사건 줄에 (드럼 낱말 ∧ 빠짐 낱말) 또는 «strips back/stripped».
"""
import collections, difflib, hashlib, json, re, sys
from pathlib import Path

A = Path.home() / "agent-comm-sunolanguage/projects/sunomusic/exchange/ace_language_pack_v0"
M = Path(sys.argv[1])
NM = lambda n: {"pre": "pre-chorus", "finalchorus": "chorus", "hook": "chorus", "drop": "chorus", "breakdown": "break"}.get(re.sub(r"[ \d]+$", "", n.lower().split(":")[0].split(" - ")[0].strip()), re.sub(r"[ \d]+$", "", n.lower().split(":")[0].split(" - ")[0].strip()))
LAB = re.compile(r"^\[((?:Intro|Verse|Pre-Chorus|Chorus|Post-Chorus|Bridge|Break|Breakdown|Interlude|Instrumental|Outro|Drop|Hook|Solo|Build|Final Chorus)(?: \d+)?(?: ?[:-] ?.{0,40})?)\]$", re.I)
DRUM = re.compile(r"\b(drums?|drum kit|kick|snare|beat|percussion|rhythm section)\b", re.I)
OUT = re.compile(r"\b(drops? out|drop(?:s|ped)? back|cuts? out|cut out|strips?|stripped|disappear\w*|silen\w+|mutes?|falls? away|removed|absent|without|leaving|pause\w*|fades? out)\b", re.I)
IN = re.compile(r"\b(enters?|re-?enters?|returns?|kicks? in|crash\w* back|back in|joins?|resumes?|begins?|starts?)\b", re.I)


def blocks(lines):
    out = []
    for l in lines:
        m = LAB.match(l.strip())
        if m:
            out.append([m.group(1), []])
        elif out:
            out[-1][1].append(l.strip("[] "))
        else:
            out.append(["(이름 없음)", [l.strip("[] ")]])
    return out


res = []
for f in ("upload_rewrites_20261128_mix10v3.json", "upload_rewrites_20261128_form4cd.json"):
    for x in json.loads((A / f).read_text())["items"]:
        mp = M / x["design_meta"]["path"].split("/")[-1]
        assert hashlib.sha256(mp.read_bytes()).hexdigest()[:16] == x["design_meta"]["sha256_16"], mp
        d = json.loads(mp.read_text())
        form = d["form"]
        bl = blocks(x["bracket_lines"])
        dn, an = [NM(s["name"]) for s in form], [NM(b[0]) for b in bl]
        pairs = {}
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, dn, an, autojunk=False).get_opcodes():
            if op == "equal":
                pairs.update({i1 + k: j1 + k for k in range(i2 - i1)})
        ev = [l for _, b in bl for l in b]
        r = {"title": x["title"], "genre": d["spec"]["genre"], "bpm_design": d["spec"]["bpm"], "bpm_ace": x["bpm"], "keys_ace": [k["key"] for k in x["keys"]], "timesig": x["timesignature"],
             "key_design": [d["spec"]["key_pc"], d["spec"]["mode"]], "style": x["style"], "design_names": dn, "ace_names": an, "matched": len(pairs), "events": len(ev),
             "per_section": [len(b) for _, b in bl], "roll": sum(bool(re.search(r"\b(fill|roll)s?\b", l, re.I)) for l in ev)}
        dr = {"out_design": 0, "out_hit": 0, "on_design": 0, "on_false": 0, "in_design": 0, "in_hit": 0, "unmatched": 0, "ex": []}
        for i, s in enumerate(form):
            on = lambda z: {"kick", "snare"} <= set(z["lanes_on"])
            off = lambda z: not {"kick", "snare"} & set(z["lanes_on"])
            t = "out" if i and off(s) and on(form[i - 1]) else "in" if i and on(s) and off(form[i - 1]) else "on" if i and on(s) and on(form[i - 1]) else None
            if not t:
                continue
            if i not in pairs:
                dr["unmatched"] += 1
                continue
            L = bl[pairs[i]][1]
            o = [l for l in L if OUT.search(l) and (DRUM.search(l) or re.search("strip", l, re.I))]
            n = [l for l in L if IN.search(l) and DRUM.search(l)]
            if t == "out":
                dr["out_design"] += 1; dr["out_hit"] += bool(o); dr["ex"].append(["out", s["name"], (o or L)[:2]])
            if t == "in":
                dr["in_design"] += 1; dr["in_hit"] += bool(n); dr["ex"].append(["in", s["name"], (n or L)[:2]])
            if t == "on":
                dr["on_design"] += 1; dr["on_false"] += bool(o)
        r["drum"] = dr
        res.append(r)
print(json.dumps(res, ensure_ascii=False, indent=1))

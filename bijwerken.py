"""Updates auto.js for daily9.am: episodes and news from the YouTube channel, leaderboards from Epoch AI and Hugging Face.

Runs every day on GitHub (.github/workflows/bijwerken.yml) and can also run by hand: python bijwerken.py
Only the Python standard library, so nothing needs to be installed. A source that fails keeps its previous data.
"""
import csv, datetime, io, json, os, re, sys, urllib.request, zipfile
import xml.etree.ElementTree as ET

HIER = os.path.dirname(os.path.abspath(__file__))
UIT = os.path.join(HIER, "auto.js")
INST = json.load(open(os.path.join(HIER, "instellingen.json"), encoding="utf-8"))
VANDAAG = datetime.date.today().isoformat()


def haal(url, tijd=60):
    req = urllib.request.Request(url, headers={"User-Agent": "daily9.am site updater"})
    with urllib.request.urlopen(req, timeout=tijd) as r:
        return r.read()


def vorige():
    try:
        t = open(UIT, encoding="utf-8").read()
        return json.loads(t[t.index("{"): t.rindex("}") + 1])
    except Exception:
        return {}


# ---------- YouTube: episodes and news ----------
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015", "m": "http://search.yahoo.com/mrss/"}


def verhalen(beschrijving, datum):
    """News lines from a video description: 'Source: Name - url' and '- title (Source) url' under 'Also today:'."""
    uit = []
    for regel in beschrijving.splitlines():
        regel = regel.strip()
        m = re.match(r"Source:\s*(.+?)\s+-\s+(https?://\S+)", regel)
        if m:
            uit.append({"src": m.group(1), "url": m.group(2), "hoofd": True})
            continue
        m = re.match(r"-\s+(.+?)\s+\(([^)]+)\)\s+(https?://\S+)", regel)
        if m:
            uit.append({"title": m.group(1), "source": m.group(2), "url": m.group(3), "date": datum})
    return uit


def youtube(oud):
    kanaal = INST.get("youtube_kanaal", "").strip()
    if not kanaal:
        print("youtube: no channel id in instellingen.json, skipped")
        return oud.get("episodes", []), oud.get("news", [])
    root = ET.fromstring(haal("https://www.youtube.com/feeds/videos.xml?channel_id=" + kanaal))
    nieuw, nieuws = [], []
    for e in root.findall("a:entry", NS):
        vid = e.findtext("yt:videoId", "", NS)
        titel = e.findtext("a:title", "", NS)
        tijd = e.findtext("a:published", "", NS)
        datum = tijd[:10]
        besch = e.findtext("m:group/m:description", "", NS)
        if not vid:
            continue
        bronnen = verhalen(besch, datum)
        # A news episode lists its sources in the description; Shorts and sponsor videos do not.
        soort = "episode" if bronnen else ("short" if "#shorts" in titel.lower() else "other")
        nieuw.append({"date": datum, "time": tijd, "kind": soort, "title": titel, "youtube": vid})
        for v in bronnen:
            if v.pop("hoofd", False):
                v = {"title": titel, "source": v["src"], "url": v["url"], "date": datum}
            nieuws.append(v)
    # The feed holds only the last 15 videos: keep older episodes from the previous run.
    gezien = {x["youtube"] for x in nieuw}
    alle = nieuw + [x for x in oud.get("episodes", []) if x["youtube"] not in gezien]
    alle.sort(key=lambda x: x.get("time") or x["date"], reverse=True)
    print(f"youtube: {len(alle)} episodes, {len(nieuws)} news items")
    return alle, (nieuws[:10] or oud.get("news", []))


# ---------- Leaderboards from Epoch AI ----------
EPOCH = {
    # key: file, score column, name column, date column, unit
    "eci": ("epoch_capabilities_index/eci_scores.csv", "eci", "Display name", "date", ""),
    "swe": ("swe_bench_verified.csv", "mean_score", "Model version", "Release date", "%"),
    "hle": ("hle_external.csv", "Accuracy", "Name", "Release date", "%"),
    "arc2": ("arc_agi_2_external.csv", "Score", "Name", "Release date", "%"),
}


GROOT = {"gpt": "GPT", "glm": "GLM", "ai": "AI", "llm": "LLM", "oss": "OSS"}


def mooi_naam(n):
    n = re.sub(r"[-_](\d{4}-\d{2}-\d{2}|\d{8})", "", n).strip()   # drop date stamps in model ids
    if " " in n or not re.search(r"[-_]", n):
        return n                                                   # already a display name
    basis, _, inzet = n.partition("_")                             # claude-opus-4-7_max -> Claude Opus 4.7 (max)
    basis = re.sub(r"(?<=\d)-(?=\d)", ".", basis)
    woorden = [GROOT.get(w.lower(), w[:1].upper() + w[1:]) for w in basis.split("-")]
    return " ".join(woorden) + (f" ({inzet})" if inzet else "")


def bord(rijen, kol, naam, datum, eenheid):
    punten = []
    for r in rijen:
        try:
            s = float(r[kol]); d = r[datum][:10]
            datetime.date.fromisoformat(d)
        except (ValueError, KeyError):
            continue
        if eenheid == "%":
            s *= 100
        punten.append({"s": round(s, 1), "d": d, "n": mooi_naam(r.get(naam) or r.get("Model version", "")), "o": r.get("Organization", "")})
    if not punten:
        return None
    top = max(punten, key=lambda p: (p["s"], p["d"]))
    # Rising: the most recently released model among the top 10.
    top10 = sorted(punten, key=lambda p: -p["s"])[:10]
    stijger = max(top10, key=lambda p: p["d"])
    # History: best score so far, one point each time the record was broken.
    hist, beste = [], None
    for p in sorted(punten, key=lambda p: (p["d"], -p["s"])):
        if beste is None or p["s"] > beste:
            beste = p["s"]
            hist.append([p["d"], p["s"]])
    return {"leader": top, "rising": stijger if stijger is not top else None, "history": hist, "unit": eenheid, "count": len(punten)}


def epoch(oud):
    z = zipfile.ZipFile(io.BytesIO(haal("https://epoch.ai/data/benchmark_data.zip", 120)))
    uit = dict(oud.get("boards", {}))
    for key, (f, kol, naam, datum, eenheid) in EPOCH.items():
        try:
            rijen = list(csv.DictReader(io.TextIOWrapper(z.open(f), "utf-8")))
            b = bord(rijen, kol, naam, datum, eenheid)
            if b:
                uit[key] = b
                print(f"epoch {key}: #1 {b['leader']['n']} {b['leader']['s']}{eenheid}")
        except Exception as e:
            print(f"epoch {key}: failed ({e}), kept old data")
    return uit


def huggingface(oud):
    lijst = json.loads(haal("https://huggingface.co/api/models?sort=trendingScore&limit=5"))
    top = [{"n": m["id"].split("/")[-1], "o": m["id"].split("/")[0], "likes": m.get("likes", 0)} for m in lijst]
    # Our own history: the #1 trending model per day, so the card can show what was hot before.
    hist = [h for h in oud.get("boards", {}).get("hf", {}).get("history", []) if h[0] != VANDAAG]
    hist.append([VANDAAG, top[0]["o"] + "/" + top[0]["n"]])
    print("huggingface: #1", top[0]["o"] + "/" + top[0]["n"])
    return {"top": top, "history": hist[-60:]}


def main():
    oud = vorige()
    data = {"updated": VANDAAG}
    for naam, stap in [("youtube", lambda: youtube(oud)), ("epoch", lambda: epoch(oud)), ("hf", lambda: huggingface(oud))]:
        try:
            r = stap()
            if naam == "youtube":
                data["episodes"], data["news"] = r
            elif naam == "epoch":
                data["boards"] = r
            else:
                data.setdefault("boards", dict(oud.get("boards", {})))["hf"] = r
        except Exception as e:
            print(f"{naam}: failed ({e}), kept old data", file=sys.stderr)
            if naam == "youtube":
                data["episodes"], data["news"] = oud.get("episodes", []), oud.get("news", [])
            else:
                data.setdefault("boards", dict(oud.get("boards", {})))
    data.setdefault("boards", oud.get("boards", {}))
    tekst = "// Written by bijwerken.py every day. Do not edit by hand: changes are overwritten.\nwindow.AUTO = " + json.dumps(data, ensure_ascii=False, indent=1) + ";\n"
    open(UIT, "w", encoding="utf-8").write(tekst)
    print("auto.js written")


if __name__ == "__main__":
    main()

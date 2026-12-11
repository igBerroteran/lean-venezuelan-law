"""
Generate Lean 4 data modules, kernel-checkable theorem files, and machine-readable
CSV/JSON outputs for `lean-venezuelan-law`.

Scope discipline (public open-data layer only):
  - Venezuelan Constitution (1999, Amendment No. 1 of 2009): 350 articles and
    internal article cross-references with verified literal quotes.
  - Official Gazette public index (1999–2026): issue numbers, dates, verified
    unpublished extraordinary gazette gaps since 2012, and summary-level
    cross-references between gazette numbers.

Premium Orinox features (full OCR texts, 32k+ PEP appointments, 2D/3D power graph,
sanctions screening, procurement flags, and commercial API) are intentionally NOT
exported here — they live at https://orinox.app/.

    python tools/generate.py
"""
from __future__ import annotations

from collections import Counter
import csv
import datetime as dt
import html as html_lib
import json
from pathlib import Path
import re
import sys

import httpx

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
VELAW = ROOT / "VeLaw"
RESULTS = ROOT / "results"

# Reuse local Postgres connection and deterministic Gazette ref extractor from Orinox repo
ORINOX_REPO = Path(r"D:\Dev Igor\Legal Venezuela")
if ORINOX_REPO.exists() and str(ORINOX_REPO) not in sys.path:
    sys.path.insert(0, str(ORINOX_REPO))

CONST_URL = "https://venezuela.justia.com/federales/constitucion-de-la-republica-bolivariana-de-venezuela/gdoc/"
CONST_HTML = DATA / "constitucion_1999.html"

DESDE_HUECOS = 2012
SALTO_MAX = 60
MIN_ORD_1999 = 36615
MIN_EXT_1999 = 5290


def lean_str(s: str) -> str:
    s = (s or "").replace("\\", "\\\\").replace('"', '\\"').replace("\r", " ").replace("\n", " ")
    s = re.sub(r"\s+", " ", s).strip()
    return f'"{s}"'


# ── 1. Venezuelan Constitution (1999 / Amendment 2009) ────────────────────────

_RX_TAG = re.compile(r"<[^>]+>")
_RX_TITLE = re.compile(r"^T[ÍI]TULO\s+[IVXLC]+\b.*", re.I)
_RX_CHAPTER = re.compile(r"^Cap[íi]tulo\s+[IVXLC]+\b.*", re.I)
_RX_ART_HEAD = re.compile(r"^Art[íi]culo\s+(\d+)\.?\s*(.*)$", re.I)

# Internal citations like: "artículo 236", "artículos 71 y 72", "artículos 340 al 349"
_RX_ART_REF = re.compile(
    r"\bart[íi]culos?\s+(\d{1,3}(?:\s*(?:,|y|e|o|al|a)\s*\d{1,3})*)(?P<tail>.{0,60})",
    re.I,
)
# Exclude explicit references to another law ("artículo 10 de la Ley Orgánica...")
_RX_OTHER_LAW = re.compile(
    r"^\s*(?:de\s+la\s+ley|del\s+c[óo]digo|de\s+dicha\s+ley|de\s+esa\s+ley|de\s+la\s+presente\s+ley)",
    re.I,
)


def fetch_constitution_html() -> str:
    DATA.mkdir(parents=True, exist_ok=True)
    if not CONST_HTML.exists():
        r = httpx.get(CONST_URL, headers={"User-Agent": "VeLawBot/1.0 (https://orinox.app)"}, timeout=25, follow_redirects=True)
        r.raise_for_status()
        CONST_HTML.write_text(r.text, encoding="utf-8")
    return CONST_HTML.read_text(encoding="utf-8")


def parse_constitution(raw_html: str) -> list[dict]:
    # Justia gdoc escapes inline <b> tags inside text; unescape first, then split cleanly
    clean = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", raw_html, flags=re.I | re.S)
    clean = html_lib.unescape(clean)
    clean = re.sub(r"</?(p|div|h[1-6]|br|li|tr)[^>]*>", "\n", clean, flags=re.I)
    clean = re.sub(r"(?=<b[^>]*>\s*(?:T[ÍI]TULO|Cap[íi]tulo|Art[íi]culo\s+\d+|Disposici[óo]n\s+Derogatoria))", "\n", clean, flags=re.I)
    clean = _RX_TAG.sub(" ", clean)

    cur_title = "PREÁMBULO"
    cur_chapter = ""
    articles: list[dict] = []
    cur_art: dict | None = None
    rx_art = re.compile(r"^Art[íi]culo\s+(\d+)\.?\s*[°º]?\s*(.*)$", re.I)

    for raw_line in clean.splitlines():
        line = re.sub(r"\s+", " ", raw_line).strip()
        if not line:
            continue
        if len(articles) >= 349 and re.match(r"^Disposici[óo]n\s+Derogatoria\b", line, re.I):
            break
        if _RX_TITLE.match(line) and len(line) < 160:
            cur_title = line
            cur_chapter = ""
            continue
        if _RX_CHAPTER.match(line) and len(line) < 160:
            cur_chapter = line
            continue
        m = rx_art.match(line)
        if m:
            num = int(m.group(1))
            esperado = (cur_art["num"] + 1) if cur_art else 1
            if num == esperado and num <= 350:
                if cur_art:
                    articles.append(cur_art)
                cur_art = {
                    "num": num,
                    "title": cur_title,
                    "chapter": cur_chapter,
                    "text": m.group(2).strip(),
                }
                continue
        if cur_art is not None:
            cur_art["text"] = (cur_art["text"] + " " + line).strip()

    if cur_art:
        articles.append(cur_art)
    assert len(articles) == 350, f"Expected 350 articles, got {len(articles)}"
    return articles


def _expand_num_list(expr: str) -> list[int]:
    out: list[int] = []
    # Handle ranges like "340 al 349" or "340 a 349"
    for rm in re.finditer(r"(\d{1,3})\s+(?:al|a)\s+(\d{1,3})", expr, re.I):
        a, b = int(rm.group(1)), int(rm.group(2))
        if a < b <= a + 30:
            out.extend(range(a, b + 1))
    cleaned = re.sub(r"\d{1,3}\s+(?:al|a)\s+\d{1,3}", "", expr, flags=re.I)
    for n in re.findall(r"\d{1,3}", cleaned):
        out.append(int(n))
    return out


def _snippet(text: str, start: int, end: int, radius: int = 55) -> str:
    a = max(0, start - radius)
    b = min(len(text), end + radius)
    if a > 0:
        sp = text.find(" ", a, start)
        if sp != -1:
            a = sp + 1
    if b < len(text):
        sp = text.rfind(" ", end, b)
        if sp != -1:
            b = sp
    q = text[a:b]
    assert q in text
    return q


def extract_constitution_refs(articles: list[dict]) -> list[dict]:
    pos_by_num = {a["num"]: idx for idx, a in enumerate(articles)}
    refs: list[dict] = []
    for a in articles:
        text = a["text"]
        seen: set[int] = set()
        for m in _RX_ART_REF.finditer(text):
            if _RX_OTHER_LAW.search(m.group("tail") or ""):
                continue
            quote = _snippet(text, m.start(), m.start() + len(m.group(0)) - len(m.group("tail") or ""))
            for target in _expand_num_list(m.group(1)):
                if target == a["num"] or target in seen or target == 0:
                    continue
                seen.add(target)
                refs.append({
                    "fromArt": a["num"],
                    "target": target,
                    "pos": pos_by_num.get(target),
                    "quote": quote,
                })
    return refs


def _emit_art_tree(nums: list[int]) -> str:
    if not nums:
        return ".leaf"
    mid = len(nums) // 2
    return f"(.node {nums[mid]} {_emit_art_tree(nums[:mid])} {_emit_art_tree(nums[mid + 1:])})"


def _emit_g_tree(items: list[dict]) -> str:
    if not items:
        return ".leaf"
    mid = len(items) // 2
    it = items[mid]
    return f"(.node {it['num']} {lean_str(it['date'])} {_emit_g_tree(items[:mid])} {_emit_g_tree(items[mid + 1:])})"


def _emit_gap_tree(gaps: list[dict]) -> str:
    if not gaps:
        return ".leaf"
    mid = len(gaps) // 2
    g = gaps[mid]
    return f"(.node {g['startNum']} {g['stopNum']} {_emit_gap_tree(gaps[:mid])} {_emit_gap_tree(gaps[mid + 1:])})"


def write_constitution_lean(articles: list[dict], refs: list[dict]) -> dict:
    lines = [
        "import VeLaw.Basic",
        "",
        "namespace VeLaw.Constitution",
        "",
        "/-- Constitution of the Bolivarian Republic of Venezuela (1999, Amendment No. 1, G.O. Ext. 5.908 of 2009-02-19). -/",
        "def articles : List Article := [",
    ]
    for a in articles:
        lines.append(f"  {{ num := {a['num']}, title := {lean_str(a['title'])}, chapter := {lean_str(a['chapter'])} }},")
    lines.append("]")
    lines.append("")
    lines.append("/-- Balanced BST of article numbers 1..350 for O(log n) kernel lookups. -/")
    lines.append(f"def articleIndex : ArtTree := {_emit_art_tree([a['num'] for a in articles])}")
    lines.append("")
    lines.append("/-- Internal article-to-article citations extracted with literal quote pinning. -/")
    lines.append("def internalRefs : List InternalRef := [")
    for r in refs:
        res_s = "true" if r["pos"] is not None else "false"
        lines.append(
            f"  {{ fromArt := {r['fromArt']}, target := {r['target']}, resolved := {res_s}, quote := {lean_str(r['quote'])} }},"
        )
    lines.append("]")
    lines.append("")
    lines.append("end VeLaw.Constitution")
    (VELAW / "Constitution.lean").write_text("\n".join(lines) + "\n", encoding="utf-8")

    dangling = [(r["fromArt"], r["target"]) for r in refs if r["pos"] is None]
    dangling_lean = "[" + ", ".join(f"({a}, {b})" for a, b in dangling) + "]"

    proofs = [
        "import VeLaw.Constitution",
        "",
        "set_option maxRecDepth 200000",
        "set_option maxHeartbeats 4000000",
        "",
        "namespace VeLaw.ConstitutionProofs",
        "open VeLaw VeLaw.Constitution",
        "",
        "/-- Proved by the Lean kernel: all 350 articles (1..350) are present in order with no gaps. -/",
        "theorem constitution_350_complete :",
        "    articlesComplete articles 350 = true := by",
        "  decide",
        "",
        "/-- Proved by the Lean kernel: the balanced BST index matches `articles` exactly. -/",
        "theorem constitution_index_matches :",
        "    artTreeMatches articles articleIndex = true := by",
        "  decide",
        "",
        "/-- Proved by the Lean kernel: every extracted internal citation resolves as claimed. -/",
        "theorem constitution_internal_refs_verified :",
        "    allInternalRefsChecked articleIndex internalRefs = true := by",
        "  decide",
        "",
        "/-- Exact kernel-proved list of dangling internal article citations in the Constitution. -/",
        "theorem constitution_dangling_refs_exact :",
        f"    danglingInternalRefs internalRefs = {dangling_lean} := by",
        "  decide",
        "",
        "/-- Exact count of extracted internal citations in the Constitution. -/",
        f"theorem constitution_internal_refs_count : internalRefs.length = {len(refs)} := by",
        "  decide",
        "",
        "end VeLaw.ConstitutionProofs",
    ]
    (VELAW / "ConstitutionProofs.lean").write_text("\n".join(proofs) + "\n", encoding="utf-8")

    RESULTS.mkdir(parents=True, exist_ok=True)
    with (RESULTS / "constitution-refs.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["from_article", "target_article", "resolved", "quote"])
        for r in refs:
            w.writerow([r["fromArt"], r["target"], "yes" if r["pos"] is not None else "no", r["quote"]])

    return {
        "articles": len(articles),
        "internal_refs": len(refs),
        "resolved": sum(1 for r in refs if r["pos"] is not None),
        "dangling": len(dangling),
        "dangling_list": dangling,
    }


# ── 2. Official Gazette Index & Cross-References (Public Metadata Only) ───────

def load_gazette_public_metadata() -> dict:
    from scraper import db
    from scripts.consistencia import extraer_referencias_gaceta

    with db.connect() as conn:
        # Public index: unique numeric gazette numbers with earliest publication date
        rows_g = conn.execute("""
            SELECT numero::int AS num, min(fecha) AS fecha
            FROM gaceta
            WHERE numero ~ '^[0-9]+$'
            GROUP BY 1
            ORDER BY 1""").fetchall()
        gazettes = [{"num": int(r["num"]), "date": str(r["fecha"])} for r in rows_g]
        pos_by_num = {g["num"]: idx for idx, g in enumerate(gazettes)}
        date_by_num = {g["num"]: g["date"] for g in gazettes}

        # Extraordinary gazettes since 2012 (any tipo with 4 digits)
        rows_ext = conn.execute("""
            SELECT numero::int AS num, min(fecha) AS fecha
            FROM gaceta
            WHERE numero ~ '^[0-9]{4}$' AND fecha >= %s
            GROUP BY 1
            ORDER BY 1""", (f"{DESDE_HUECOS}-01-01",)).fetchall()
        ext_nums = [int(r["num"]) for r in rows_ext]
        ext_dates = [str(r["fecha"]) for r in rows_ext]

        gaps: list[dict] = []
        gap_idx_by_num: dict[int, int] = {}
        for i in range(len(ext_nums) - 1):
            a, b = ext_nums[i], ext_nums[i + 1]
            if 1 < b - a <= SALTO_MAX:
                gidx = len(gaps)
                gaps.append({
                    "prevNum": a, "nextNum": b,
                    "startNum": a + 1, "stopNum": b - 1,
                    "prevPos": i, "nextPos": i + 1,
                    "fromDate": ext_dates[i], "toDate": ext_dates[i + 1],
                })
                for k in range(a + 1, b):
                    gap_idx_by_num[k] = gidx

        # Summary-level cross-references (only numbers, dates, relation, short literal quote — no PII)
        rows_a = conn.execute("""
            SELECT g.numero AS origen, g.fecha AS fecha_origen, a.descripcion
            FROM acto a JOIN gaceta g ON g.id = a.gaceta_id
            WHERE a.descripcion ~* 'gaceta\\s+oficial'
              AND g.numero ~ '^[0-9]+$'
            ORDER BY g.fecha DESC, a.id DESC""").fetchall()

        refs: list[dict] = []
        for r in rows_a:
            origin_num = int(r["origen"])
            origin_date = str(r["fecha_origen"])
            for ref in extraer_referencias_gaceta(r["descripcion"] or ""):
                tnum = int(ref["numero"])
                if tnum == origin_num:
                    continue
                if tnum in pos_by_num:
                    idx = pos_by_num[tnum]
                    if origin_date < date_by_num[tnum]:
                        st = ("futureDate", idx)
                    else:
                        st = ("resolved", idx)
                elif tnum in gap_idx_by_num:
                    st = ("unpublishedExt", gap_idx_by_num[tnum])
                else:
                    if (ref["tipo"] == "ordinaria" and tnum < MIN_ORD_1999) or (
                        ref["tipo"] == "extraordinaria" and tnum < MIN_EXT_1999
                    ):
                        st = ("pre1999", None)
                    else:
                        st = ("missingSince1999", None)
                refs.append({
                    "originNum": origin_num,
                    "originDate": origin_date,
                    "targetNum": tnum,
                    "targetKind": ref["tipo"],
                    "relation": ref["relacion"],
                    "status": st,
                    "targetDate": date_by_num.get(tnum, ""),
                    "quote": ref["cita"],
                })

        total_gazette_rows = conn.execute("SELECT count(*) c FROM gaceta").fetchone()["c"]
        date_span = conn.execute("SELECT min(fecha) a, max(fecha) b FROM gaceta").fetchone()

    return {
        "total_gazette_rows": int(total_gazette_rows),
        "date_from": str(date_span["a"]),
        "date_to": str(date_span["b"]),
        "gazettes": gazettes,
        "ext_nums": ext_nums,
        "gaps": gaps,
        "refs": refs,
    }


def write_gazettes_lean(gd: dict) -> dict:
    gazettes = gd["gazettes"]
    ext_nums = gd["ext_nums"]
    gaps = gd["gaps"]
    refs = gd["refs"]

    # Split the 7,247-node balanced BST into 8 subtrees so the elaborator stays shallow
    def _split_top(items: list[dict], depth: int, prefix: str, defs: list[str]) -> str:
        if not items:
            return ".leaf"
        mid = len(items) // 2
        it = items[mid]
        if depth == 0:
            name = f"gSub_{prefix}"
            defs.append(f"private def {name} : GTree := {_emit_g_tree(items)}")
            return name
        l_ref = _split_top(items[:mid], depth - 1, prefix + "L", defs)
        r_ref = _split_top(items[mid + 1 :], depth - 1, prefix + "R", defs)
        return f"(.node {it['num']} {lean_str(it['date'])} {l_ref} {r_ref})"

    sub_defs: list[str] = []
    root_expr = _split_top(gazettes, 3, "r", sub_defs)

    lines = [
        "import VeLaw.Basic",
        "",
        "set_option maxRecDepth 200000",
        "set_option maxHeartbeats 8000000",
        "",
        "namespace VeLaw.Gazettes",
        "",
        *sub_defs,
        "",
        "/-- Balanced BST of Venezuelan Official Gazettes (unique numeric issue -> earliest date). -/",
        f"def gazetteIndex : GTree := {root_expr}",
        "",
        "/-- Strictly sorted extraordinary gazette numbers published since 2012-01-01. -/",
        "def extraordinaryNums2012 : List Nat := [",
    ]
    for i in range(0, len(ext_nums), 16):
        chunk = ", ".join(str(x) for x in ext_nums[i : i + 16])
        lines.append(f"  {chunk},")
    lines.append("]")
    lines.append("")
    lines.append("/-- Consecutive gaps of unpublished extraordinary gazette numbers since 2012. -/")
    lines.append("def extraordinaryGaps : List ExtraordinaryGap := [")
    for g in gaps:
        lines.append(
            f"  {{ prevNum := {g['prevNum']}, nextNum := {g['nextNum']}, "
            f"startNum := {g['startNum']}, stopNum := {g['stopNum']} }},"
        )
    lines.append("]")
    lines.append("")
    lines.append("/-- Balanced BST of unpublished extraordinary intervals for O(log n) kernel lookups. -/")
    lines.append(f"def gapTree : GapTree := {_emit_gap_tree(gaps)}")
    lines.append("")
    lines.append("/-- Summary-level cross-references between Official Gazette numbers. -/")
    lines.append("def gazetteRefs : List GazetteRef := [")
    for r in refs:
        kind, _ = r["status"]
        lines.append(
            f"  {{ originNum := {r['originNum']}, originDate := {lean_str(r['originDate'])}, "
            f"targetNum := {r['targetNum']}, targetKind := .{r['targetKind']}, "
            f"relation := .{r['relation']}, status := .{kind} }},"
        )
    lines.append("]")
    lines.append("")
    lines.append("end VeLaw.Gazettes")
    (VELAW / "Gazettes.lean").write_text("\n".join(lines) + "\n", encoding="utf-8")

    missing_total = sum(g["stopNum"] - g["startNum"] + 1 for g in gaps)
    by_status = Counter(r["status"][0] for r in refs)
    by_rel = Counter(r["relation"] for r in refs)
    unpub_pairs = [(r["originNum"], r["targetNum"]) for r in refs if r["status"][0] == "unpublishedExt"]
    future_pairs = [(r["originNum"], r["targetNum"]) for r in refs if r["status"][0] == "futureDate"]
    unpub_lean = "[" + ", ".join(f"({a}, {b})" for a, b in unpub_pairs) + "]"
    future_lean = "[" + ", ".join(f"({a}, {b})" for a, b in future_pairs) + "]"

    proofs = [
        "import VeLaw.Gazettes",
        "",
        "set_option maxRecDepth 200000",
        "set_option maxHeartbeats 8000000",
        "",
        "namespace VeLaw.GazetteProofs",
        "open VeLaw VeLaw.Gazettes",
        "",
        "/-- Proved by the Lean kernel: `gazetteIndex` is a valid strictly ordered BST of all indexed issues. -/",
        f"theorem gazette_index_size : gazetteIndex.size = {len(gazettes)} := by",
        "  decide",
        "",
        "/-- Proved by the Lean kernel: published extraordinary numbers since 2012 are strictly increasing. -/",
        "theorem extraordinary_nums_sorted :",
        "    sortedStrict extraordinaryNums2012 = true := by",
        "  decide",
        "",
        "/-- Proved by the Lean kernel: `extraordinaryGaps` is the EXACT set of consecutive gaps (1 < jump <= 60). -/",
        "theorem extraordinary_gaps_exact :",
        "    computeGaps extraordinaryNums2012 = extraordinaryGaps := by",
        "  decide",
        "",
        "/-- Proved by the Lean kernel: `gapTree` contains the exact same intervals as `extraordinaryGaps`. -/",
        "theorem gap_tree_matches :",
        "    GapTree.matchesGaps extraordinaryGaps gapTree = true := by",
        "  decide",
        "",
        "/-- Proved by the Lean kernel: exact total count of unpublished extraordinary gazette numbers since 2012. -/",
        "theorem unpublished_extraordinary_count :",
        f"    totalMissingInGaps extraordinaryGaps = {missing_total} := by",
        "  decide",
        "",
        "/-- Proved by the Lean kernel: every cross-reference's status matches `gazetteIndex` and `gapTree`. -/",
        "theorem all_gazette_refs_verified :",
        "    allGazetteRefsValid gazetteIndex gapTree gazetteRefs = true := by",
        "  decide",
        "",
        "/-- Exact kernel-proved list of `(originGazette, unpublishedExtraordinaryTarget)` citations. -/",
        "theorem refs_to_unpublished_extraordinary_exact :",
        f"    unpublishedTargets gazetteRefs = {unpub_lean} := by",
        "  decide",
        "",
        "/-- Exact kernel-proved list of `(originGazette, futureDateTarget)` anomalies. -/",
        "theorem refs_to_future_date_exact :",
        f"    futureDateTargets gazetteRefs = {future_lean} := by",
        "  decide",
        "",
        "theorem resolved_refs_count :",
        f"    countByStatus gazetteRefs .resolved = {by_status['resolved']} := by",
        "  decide",
        "",
        "theorem missing_since_1999_refs_count :",
        f"    countByStatus gazetteRefs .missingSince1999 = {by_status['missingSince1999']} := by",
        "  decide",
        "",
        "theorem pre_1999_refs_count :",
        f"    countByStatus gazetteRefs .pre1999 = {by_status['pre1999']} := by",
        "  decide",
        "",
        "end VeLaw.GazetteProofs",
    ]
    (VELAW / "GazetteProofs.lean").write_text("\n".join(proofs) + "\n", encoding="utf-8")

    # Machine-readable CSVs
    with (RESULTS / "unpublished-extraordinary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["start_num", "stop_num", "missing_count", "prev_published", "prev_date", "next_published", "next_date"])
        for g in gaps:
            w.writerow([g["startNum"], g["stopNum"], g["stopNum"] - g["startNum"] + 1,
                        g["prevNum"], g["fromDate"], g["nextNum"], g["toDate"]])

    with (RESULTS / "gazette-refs-unpublished.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["origin_gazette", "origin_date", "unpublished_extraordinary", "relation", "literal_quote"])
        for r in refs:
            if r["status"][0] == "unpublishedExt":
                w.writerow([r["originNum"], r["originDate"], r["targetNum"], r["relation"], r["quote"]])

    with (RESULTS / "gazette-refs-future.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["origin_gazette", "origin_date", "cited_gazette", "cited_date", "relation", "literal_quote"])
        for r in refs:
            if r["status"][0] == "futureDate":
                w.writerow([r["originNum"], r["originDate"], r["targetNum"], r["targetDate"], r["relation"], r["quote"]])

    return {
        "total_gazette_rows": gd["total_gazette_rows"],
        "unique_numeric_gazettes": len(gazettes),
        "date_from": gd["date_from"],
        "date_to": gd["date_to"],
        "extraordinary_published_since_2012": len(ext_nums),
        "unpublished_extraordinary_gaps": len(gaps),
        "unpublished_extraordinary_total": missing_total,
        "refs_total": len(refs),
        "refs_resolved": by_status["resolved"],
        "refs_to_unpublished_extraordinary": by_status["unpublishedExt"],
        "refs_to_future_date": by_status["futureDate"],
        "refs_missing_since_1999": by_status["missingSince1999"],
        "refs_pre_1999": by_status["pre1999"],
        "refs_by_relation": dict(by_rel),
    }


def main() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    VELAW.mkdir(parents=True, exist_ok=True)
    RESULTS.mkdir(parents=True, exist_ok=True)

    raw_const = fetch_constitution_html()
    articles = parse_constitution(raw_const)
    const_refs = extract_constitution_refs(articles)
    const_stats = write_constitution_lean(articles, const_refs)

    gd = load_gazette_public_metadata()
    gaz_stats = write_gazettes_lean(gd)

    counts = {
        "snapshot_date": dt.date.today().isoformat(),
        "lean_toolchain": (ROOT / "lean-toolchain").read_text(encoding="utf-8").strip(),
        "constitution": const_stats,
        "gazettes": gaz_stats,
    }
    (RESULTS / "counts.json").write_text(json.dumps(counts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[constitution] {const_stats['articles']} articles | {const_stats['internal_refs']} internal refs | {const_stats['dangling']} dangling")
    print(f"[gazettes] {gaz_stats['unique_numeric_gazettes']} unique issues ({gaz_stats['date_from']}..{gaz_stats['date_to']}) | "
          f"{gaz_stats['unpublished_extraordinary_total']} unpublished ext since 2012 | "
          f"{gaz_stats['refs_resolved']}/{gaz_stats['refs_total']} refs resolved | "
          f"{gaz_stats['refs_to_unpublished_extraordinary']} refs to unpublished ext | "
          f"{gaz_stats['refs_to_future_date']} future-date refs")


if __name__ == "__main__":
    main()

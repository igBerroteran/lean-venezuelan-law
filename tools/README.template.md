<!-- Generated from tools/README.template.md by tools/render_readme.py. Edit the template, not this file. -->
# lean-venezuelan-law

Venezuelan constitutional structure and Official Gazette structural integrity,
written in **Lean 4**, so a proof checker can mechanically verify what the official
record says about itself and prove where it breaks.

> [!IMPORTANT]
> **Not an official government site.** This is an independent open-data research
> project built from Venezuelan public sources. For the authoritative legal text,
> consult the Official Gazette of the Bolivarian Republic of Venezuela.

Every number below is filled in automatically by `tools/render_readme.py` from
[`results/counts.json`](results/counts.json) (snapshot: **{snapshot_date}**, Lean
toolchain: `{lean_toolchain}`). No number is typed by hand.

*Leer en español: [README.es.md](README.es.md).*

## In one minute (proved by the Lean 4 kernel)

### 1. Official Gazette Index (1999–2026)
- **{unique_numeric_gazettes:,}** unique numeric Official Gazettes indexed (`{date_from}` to `{date_to}`, from {total_gazette_rows:,} total records).
- **{unpublished_extraordinary_total:,} unpublished Extraordinary Gazette numbers** since 2012 across **{unpublished_extraordinary_gaps}** verified consecutive numbering gaps (`results/unpublished-extraordinary.csv`) — numbers skipped in the official sequence that do not appear in `gacetaoficial.gob.ve` or public archives.
- **{refs_total:,}** summary-level cross-references between Gazette numbers checked by the Lean 4 kernel:
  - **{refs_resolved:,}** resolved to an indexed Gazette with `origin_date >= target_date`.
  - **{refs_to_unpublished_extraordinary}** official acts citing **unpublished Extraordinary Gazettes** (`results/gazette-refs-unpublished.csv`) — proving from the State's own later decrees that those unpublished issues exist and were subsequently reformed or ruled on.
  - **{refs_to_future_date}** citations pointing to a Gazette whose indexed date is **later** than the citing Gazette (`results/gazette-refs-future.csv`).
  - **{refs_missing_since_1999}** citations to post-1999 Gazettes missing from the index (and **{refs_pre_1999}** valid citations to pre-1999 Gazettes, kept separate so historical references never inflate fault counts).

### 2. Constitution of Venezuela (1999, Amendment No. 1 of 2009)
- **{const_articles}** articles (`1..350`) proved complete with no missing or out-of-order articles (`VeLaw.ConstitutionProofs.constitution_350_complete`).
- **{const_refs}** explicit numbered internal article cross-references extracted with literal quote pinning (`assert quote in article_text`): **{const_resolved}** resolved, **{const_dangling}** dangling (`results/constitution-refs.csv`).

## What the Lean 4 kernel proves (and what it does not)

Every theorem in [`VeLaw/ConstitutionProofs.lean`](VeLaw/ConstitutionProofs.lean) and
[`VeLaw/GazetteProofs.lean`](VeLaw/GazetteProofs.lean) is checked with `by decide` —
**no `sorry`, no `admit`, no `axiom`, no `native_decide`**.

- **Proved by the kernel:**
  - All 350 articles of the Constitution exist in exact sequence `1..350`.
  - Every extraordinary gap since 2012 is a strict consecutive jump between two published extraordinary gazette numbers, and their missing numbers sum to **{unpublished_extraordinary_total:,}**.
  - Every extracted Gazette cross-reference's status (resolved, future date, unpublished extraordinary, pre-1999, missing since 1999) matches `gazetteIndex` and `extraordinaryGaps`, and the lists of citations to unpublished extraordinaries and future dates are exact.
- **Not proved by the kernel (stated plainly):**
  - Extraction recall/precision on plain-text summaries is measured separately, not proved by Lean.
  - Cross-references in this repo cover Official Gazette summaries (`acto.descripcion`), not full scanned OCR bodies.
  - Lean checks structure and numbering, never legal interpretation or constitutionality.

## Machine-readable outputs

- [`results/counts.json`](results/counts.json) — all counts on this page
- [`results/unpublished-extraordinary.csv`](results/unpublished-extraordinary.csv) — all {unpublished_extraordinary_gaps} unpublished extraordinary gazette gaps since 2012
- [`results/gazette-refs-unpublished.csv`](results/gazette-refs-unpublished.csv) — official acts citing unpublished extraordinary gazettes (with literal quotes)
- [`results/gazette-refs-future.csv`](results/gazette-refs-future.csv) — citations pointing to a later-dated gazette
- [`results/constitution-refs.csv`](results/constitution-refs.csv) — internal article references in the Constitution

## Open data here vs. full platform on Orinox

This repository publishes **structural law data and Lean 4 proofs** under the MIT license.
If you need operational intelligence, due diligence, or full-text search over Venezuelan
public records, those capabilities live on **[Orinox](https://orinox.app/)**:

| Capability | `lean-venezuelan-law` (MIT) | [Orinox](https://orinox.app/) |
|---|---|---|
| Constitution structure & Lean 4 proofs | Included | Included |
| Public Gazette index, unpublished gaps & cross-ref proofs | Included | Included + daily `/calidad` audit |
| Full extracted & OCR texts of Gazettes (3,400+) & TSJ rulings (2,400+) | — | **Orinox** |
| Interactive 2D/3D Power Graph & 32,000+ PEP appointments | — | **Orinox** |
| OFAC / EU / UK / Canada / DOJ / ICIJ sanctions screening & reports | — | **Orinox** |
| Public procurement red flags, budget tracking & commercial `/api/v1` | — | **Orinox** |

## Build & verify locally

```bash
lake build VeLaw
```

To regenerate the Lean files and README from sources (see [`AGENTS.md`](AGENTS.md) to
contribute additional Venezuelan codes such as the Civil Code, Tax Code, or Labor Law):

```bash
python tools/generate.py
lake build VeLaw
python tools/render_readme.py
```

## Related work

Built in the tradition of [lexifina/lean-us-law](https://github.com/lexifina/lean-us-law),
[richardsondx/lean-canadian-law](https://github.com/richardsondx/lean-canadian-law),
[renoirvieir4/lean-brazilian-civil-code](https://github.com/renoirvieir4/lean-brazilian-civil-code),
and [degrootruben/lean-dutch-law](https://github.com/degrootruben/lean-dutch-law).

## License

Code: MIT ([LICENSE](LICENSE)). Venezuelan laws and Official Gazettes are public official texts.

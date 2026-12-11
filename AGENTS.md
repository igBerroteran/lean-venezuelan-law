# AGENTS.md — Formalization & Verification Agent Protocol (`lean-venezuelan-law`)

This repository formalizes public Venezuelan constitutional and statutory structure,
plus public Official Gazette structural integrity checks, in **Lean 4** so the
Lean proof kernel can verify every structural claim mechanically.

It is an independent open-source project built from public sources and maintained
alongside [Orinox](https://orinox.app/).

## Scope Boundary (Public Open Data vs. Orinox Commercial Platform)

Keep a strict separation between this MIT repository and commercial Orinox features:

- **Belongs in this repo (open, kernel-checked):**
  - Consolidated text structure of Venezuelan Constitution and Codes (titles, chapters, articles, subdivisions).
  - Article-to-article and statute-to-statute cross-reference graphs and Lean 4 `decide` proofs.
  - Public Official Gazette metadata index (`issue_number`, `date`, `kind`) and kernel-checked gap / cross-reference proofs.
  - Typed normative rules (`duties`, `prohibitions`, `permissions`, `definitions`) anchored by literal quotes.
- **Does NOT belong in this repo (reserved for [Orinox](https://orinox.app/)):**
  - Full OCR archives of Official Gazettes and Supreme Court (TSJ) rulings.
  - Personal data / PEP appointment graphs (2D/3D), career timelines, or private-party records.
  - Sanctions cross-matching (OFAC, EU, UK, Canada, DOJ, ICIJ), public procurement red flags, or due-diligence reports.
  - Secrets, `.env` values, or raw Postgres dumps.

## Target Queue for Contributing Agents

Any coding agent (or human + agent) can extend this repo one instrument at a time:

| Block ID | Instrument | Source | Status |
|---|---|---|---|
| `const-1999` | Constitución de la República Bolivariana de Venezuela (350 arts., Amendment 2009) | G.O. Ext. 5.908 | **Done (Structure + Refs)** |
| `gazettes-index` | Official Gazette Metadata Index (1999–2026) & Unpublished Extraordinary Gaps | Orinox public index | **Done (Kernel-proved)** |
| `cot-2014` | Código Orgánico Tributario | G.O. Ext. 6.152 / 6.507 | Open |
| `cc-1982` | Código Civil de Venezuela (1.995 arts.) | G.O. Ext. 2.990 | Open |
| `lottt-2012` | Ley Orgánica del Trabajo, los Trabajadores y las Trabajadoras | G.O. Ext. 6.076 | Open |
| `ccom-1955` | Código de Comercio | G.O. Ext. 475 | Open |
| `cp-2005` | Código Penal | G.O. Ext. 5.768 | Open |

## Mandatory Verification Rules (Layers 0–4)

Every pull request adding a statute or rule block must satisfy all 5 gates:

1. **Layer 0 — Zero Escape Hatches:** No `sorry`, no `admit`, no `axiom`, and no `native_decide` anywhere in `VeLaw/`. Every theorem must be checked by the Lean 4 kernel (`by decide`).
2. **Layer 1 — Reproducible Generation:** Generated `.lean` files and `results/*.csv` / `results/counts.json` must be produced by `tools/`, never hand-edited. Run `python tools/render_readme.py` after updating `results/counts.json` so README numbers stay synced.
3. **Layer 2 — Position-Indexed O(1) Checks:** Cross-references must store their precomputed index position (`pos : Option Nat` or `GazetteRefStatus`) so the kernel checks the exact fault list without O(n^2) memory blowups.
4. **Layer 3 — Quote Pinning:** Every extracted reference or semantic rule must store a literal `quote` that appears verbatim as a substring of the source text (`assert quote in source_text`).
5. **Layer 4 — Two-Reader Rule for Semantic Claims:** Structural existence/gaps are proved by Lean (`decide`). Any semantic finding (conflicting definitions, logical gaps, outdated wording) requires two independent readings (preferably across distinct model families) and must be labeled as *reviewed finding*, never *kernel-proved*.

## Local Verification Commands

```bash
python tools/generate.py
lake build VeLaw
python tools/render_readme.py
# Verify zero forbidden escapes:
grep -rnE "\b(sorry|admit|native_decide|axiom)\b" VeLaw/ && exit 1 || echo "CLEAN"
```

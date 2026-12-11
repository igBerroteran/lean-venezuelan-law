<!-- Generado desde tools/README.es.template.md por tools/render_readme.py. Edita la plantilla, no este archivo. -->
# lean-venezuelan-law

Estructura constitucional de Venezuela e integridad estructural de las Gacetas Oficiales,
escritas en **Lean 4**, para que un verificador formal compruebe mecánicamente qué dice
el registro oficial sobre sí mismo y demuestre dónde falla.

> [!IMPORTANT]
> **No es un sitio oficial del Estado.** Es un proyecto independiente de datos abiertos
> construido sobre fuentes públicas de Venezuela. Para el texto con valor legal, consulta
> la Gaceta Oficial de la República Bolivariana de Venezuela.

Cada número de esta página se genera automáticamente con `tools/render_readme.py` desde
[`results/counts.json`](results/counts.json) (corte: **{snapshot_date}**, toolchain Lean:
`{lean_toolchain}`). Ninguna cifra se escribe a mano.

*Read in English: [README.md](README.md).*

## En un minuto (probado por el kernel de Lean 4)

### 1. Índice de Gacetas Oficiales (1999–2026)
- **{unique_numeric_gazettes:,}** Gacetas Oficiales numéricas únicas indexadas (`{date_from}` a `{date_to}`, de {total_gazette_rows:,} registros totales).
- **{unpublished_extraordinary_total:,} números de Gacetas Extraordinarias no publicadas** desde 2012 en **{unpublished_extraordinary_gaps}** huecos consecutivos verificados (`results/unpublished-extraordinary.csv`): números que existen en la secuencia oficial pero cuyo contenido no circula en `gacetaoficial.gob.ve` ni en índices públicos.
- **{refs_total:,}** referencias cruzadas entre números de Gaceta extraídas de sumarios y comprobadas por el kernel de Lean 4:
  - **{refs_resolved:,}** resueltas a una Gaceta indexada con fecha igual o anterior.
  - **{refs_to_unpublished_extraordinary}** actos oficiales que citan **Gacetas Extraordinarias no publicadas** (`results/gazette-refs-unpublished.csv`): demuestran, con las propias reformas y sentencias posteriores del Estado, qué se decidió dentro de gacetas que nunca circularon.
  - **{refs_to_future_date}** citas que apuntan a una Gaceta con fecha **posterior** a la citante (`results/gazette-refs-future.csv`).
  - **{refs_missing_since_1999}** citas a gacetas desde 1999 ausentes del índice (y **{refs_pre_1999}** citas válidas anteriores a 1999, separadas para no inflar falsos positivos).

### 2. Constitución de Venezuela (1999, Enmienda N° 1 de 2009)
- **{const_articles}** artículos (`1..350`) probados completos y en orden exacto (`VeLaw.ConstitutionProofs.constitution_350_complete`).
- **{const_refs}** citas numéricas internas entre artículos extraídas con cita textual literal verificada (`quote pinning`): **{const_resolved}** resueltas, **{const_dangling}** rotas (`results/constitution-refs.csv`).

## Datos abiertos aquí vs. plataforma completa en Orinox

Este repositorio publica **estructura normativa y pruebas en Lean 4** bajo licencia MIT.
Las capacidades operativas, de investigación y debida diligencia viven exclusivamente en
**[Orinox](https://orinox.app/)**:

| Capacidad | `lean-venezuelan-law` (MIT) | [Orinox](https://orinox.app/) |
|---|---|---|
| Estructura constitucional y teoremas en Lean 4 | Incluido | Incluido |
| Índice público de Gacetas, huecos de extraordinarias y pruebas de citas | Incluido | Incluido + auditoría diaria `/calidad` |
| Textos completos y OCR de Gacetas (3.400+) y sentencias TSJ (2.400+) | — | **Orinox** |
| Grafo de poder interactivo 2D/3D y 32.000+ designaciones PEP | — | **Orinox** |
| Cruces OFAC / UE / Reino Unido / Canadá / DOJ / ICIJ e informes | — | **Orinox** |
| Contrataciones públicas, indicios, presupuesto y API comercial `/api/v1` | — | **Orinox** |

## Cómo verificar o contribuir con un agente

```bash
lake build VeLaw
```

Consulta [`AGENTS.md`](AGENTS.md) para el protocolo de agentes y la cola de códigos
venezolanos pendientes (Código Orgánico Tributario, Código Civil, LOTTT, Código de
Comercio y Código Penal). Ningún PR puede usar `sorry`, `admit`, `axiom` ni `native_decide`.

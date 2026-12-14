# Research activity data platform

A research group needs to answer questions like *How many papers did we publish last year?* and *Which projects received funding?* The platform brings spreadsheets, manual submissions and research records into a single searchable dashboard.

Built as a Computer Science final degree project for the HULAT group at Universidad Carlos III de Madrid.

[Sample workbook](docs/research-demo.xlsx) · [Technical guide in Spanish](docs/technical-guide.es.md) · [Test plan](docs/plan_pruebas.md)

## Try the data import

The [sample workbook](docs/research-demo.xlsx) contains fictional records. Download it to inspect the input format, or generate a fresh copy from the repository root with Python 3.11+ in a virtual environment.

```bash
python -m pip install pandas openpyxl pytest
python scripts/sample_workbook.py
python -m pytest -q backend/tests/test_sample_workbook.py
```

The script writes `data/raw/data.xlsx` and reads it back through the application's Excel reader and validation rules. It refuses to overwrite a file. Pass another output path if you already have data. This exercise runs without a database or API key.

| Sheet | Valid rows | What to check |
| --- | ---: | --- |
| PUBLICACIONES | 9 | 2 articles in 2022, 3 in 2023 and 4 in 2024 |
| PROYECTOS_INVESTIGACION | 3 | Funding totals 54,500 across three projects |
| INFORMES | 3 | One report per year from 2023 to 2025 |

The test also changes one year to invalid text and verifies that the validator flags precisely that row.

## From workbook to dashboard

```mermaid
flowchart LR
  A[Excel] --> C[Staging]
  B[Manual forms] --> C
  C --> D{Valid row?}
  D -->|Yes| E[PostgreSQL]
  D -->|No| F[Import report]
  E --> G[FastAPI]
  G --> H[React dashboard]
  G --> I[Research assistant]
```

- **Data quality.** The [import schema](backend/src/etl/import_schema.py) defines eight record types. The [validators](backend/src/etl/transform/validators.py) check required columns, dates, numeric fields and duplicate identifiers.
- **Research reporting.** The [dashboard](frontend/src/App.tsx) covers publications, projects, industrial property, reports, outreach, training, awards and theses.
- **Natural language queries.** The [assistant](backend/src/app_api/services/assistant) uses SQL for structured questions and document retrieval for questions that need supporting text.

## Full application

The [original engineering guide](docs/technical-guide.es.md) covers the API, database model, Docker Compose and frontend. A fresh database requires the PostgreSQL initialization schema (`db/init/01_core.sql`), which is absent from this public snapshot. The offline exercise above covers Excel ingestion and validation only. The optional AI features also require provider configuration.

The [backend tests](backend/tests) cover import rules, API behaviour and assistant routing. The [test plan](docs/plan_pruebas.md) explains the scope of the frontend tests and remaining integration work.

# Insurance Business Intelligence & Data Quality Platform
**Implementation specification v1.0 · Project 05 · repository: insurance-bi**

## 1. Mind map and objective

```text
Public synthetic claims + annual beneficiary summaries
  → raw staging → six data-quality dimensions → quarantine + valid records
  → relational SQL warehouse → reusable KPI queries + reconciliation
  → five dashboard pages → exports + evidence
```

Health insurance analysts need reliable data before using claims and enrollment metrics. Build an independent BI/data-governance pipeline inspired by CV Pack p.163 (six data-profiling indicators and five Tableau dashboards), using public synthetic claims data. This is not PwC client work, a claim approval system, an actual cost reduction project or underwriting model. Implement six precisely defined quality dimensions and five functional dashboard pages. Public data is structurally realistic but synthetic and unsuitable for population-level inference.

## Execution contract for the coding agent (read before writing code)

You are the implementer, not the architect. Follow project-specific settings when they differ from a shared default. At the beginning of each coding session, inspect existing files and STATUS.md; preserve working code, run the next outstanding gate, and write all required source files rather than returning pseudocode. Use the exact public interfaces and artifacts listed below; if a spec requires a minor implementation detail not explicitly named, choose the simplest deterministic implementation that satisfies its tests and document the decision. Treat this document as the authoritative task specification. Implement the required MVP in the stated order. Do not silently change the dataset, split, metric, algorithm, requirements, or deliverable format. If a required source is inaccessible, implement and test the offline fixtures, mark the real-data stage BLOCKED, provide the exact acquisition instruction, and do not invent results. Do not ask for decisions already fixed here. Ask only for unavailable inputs, permission, or an incompatibility that cannot be resolved safely. Optional features are not release blockers and must not delay the core pipeline.

### Global constraints and engineering conventions

- Target a normal Windows 10/11 or Linux laptop, Python 3.11 (64-bit), CPU only, 4+ logical cores, approximately 8 GB RAM; C++ project uses C++17. No billing, credits, keys, commercial API, mandatory GPU, cloud deployment, or paid service. Internet is needed once for public data/dependency/model downloads; all subsequent processing works locally. Manual download is acceptable. Respect source licenses, attribution, and terms; no secret keys, scraped paywalls, or private company data.
- Default project directory is the exact slug in this spec. Each project is independently runnable, with its own virtual environment and Git repository. Never depend on another project being installed. Path handling with pathlib or std::filesystem; relative to repo root, not a hard-coded user's home path. UTF-8. On Windows execute commands in PowerShell; use quoted paths and python -m forms. Avoid admin privileges.
- Data policy: raw sources are immutable. Write derived data to data/processed or outputs only; gitignore .venv, raw/cache data, models/weights, generated large files, .env, and personal details. Keep compact fixtures, source manifest, code, config, tests, small example outputs. Do not redistribute third-party data/models unless license permits. No real personally identifying healthcare or customer data. Do not upload input data externally.
- Reproducibility: seed 42 unless stated otherwise. Store model parameters, row counts at every filter, data split definitions, SHA-256 inputs, code revision (or unknown), OS, CPU, RAM if known, dependency versions and wall-clock measurements. Save every run in outputs/runs/<run_id>/, with run_id UTC YYYYMMDDTHHMMSSZ plus a unique suffix. Do not overwrite prior run. JSON must be valid (no NaN/Infinity; use null). CSV headers stable. Numeric metrics include units and denominator.
- For Python use explicit typing of public functions, docstrings with inputs/outputs, logging, clear user-facing error and nonzero exit status on invalid data, bounded memory, zero silent exception handlers. Keep business logic out of UI; UI invokes functions or reads verified artifacts. All dependency installs stay in .venv. Commit requirements.txt (initial tested version set listed per project) and create requirements-lock.txt using python -m pip freeze after a working installation. If a compatible patch is needed, record the reason in CHANGELOG.md; don't silently change library algorithms.
- CPU default max four workers; avoid concurrent model jobs and oversubscription. Set OMP_NUM_THREADS=4, OPENBLAS_NUM_THREADS=4, MKL_NUM_THREADS=4 before importing numeric packages if applicable (or use threadpoolctl); offer --threads 1..4. Free disk check before large download; no unlimited retries, huge model downloads or full-corpus RAM loading. Record actual resource usage/time; estimates are not claims.
- Every stage writes explicit artifacts. Validate schemas, ranges, foreign keys/duplicate rules where applicable; don't mix fixtures with real-data outputs. A test fixture may demonstrate logic only, never a CV-scale outcome. Distinguish run modes fixture, public_data, and synthetic_benchmark in run metadata and UI.
- For ML fit all preprocessing, feature selection, thresholds, scalers and models using training data only; validation selects configuration; test is held out, never used to optimize. Deduplicate or group BEFORE splitting where indicated. Report both successes and failures. Never tune data, labels, cherry-pick subsets or change the definition of a target to hit a CV number. Report realistic performance with baseline and uncertainty/limitations. No real-world operational cost or user-adoption claims from simulation.
- Use small numbered commits or progress checklist after each gate. Keep STATUS.md updated: phase, PASS/FAIL/BLOCKED, command run, output file, issue, next step. No placeholder code, unimplemented TODO in mandatory paths, fabricated log output, or claiming a test ran when it did not. A blocked data download does not excuse missing fixture tests.

### Standard report contract

Create outputs/runs/<run_id>/manifest.json with at least:
```json
{"run_id":"20261216T120000Z-a1","project":"PROJECT_SLUG","mode":"fixture","seed":42,"started_at_utc":"2026-12-16T12:00:00Z","sources":[{"path":"data/raw/input.csv","sha256":"<computed>","rows":null,"url":"<source>","license":"<verified or unknown>"}],"config":{},"environment":{"python_or_compiler":"<actual>","platform":"<actual>","cpu":"<actual>","threads":4},"status":"PASS|FAIL|BLOCKED"}
```
Create metrics.json, report.md, and any project-specific tables/charts. metrics.json includes actual numeric metrics, metric definition, baseline, sample sizes, split/mode, and whether benchmark target was met (true/false/null). report.md summarizes scope, method, preprocessing, metrics/baselines, checks, failure cases, hardware, elapsed time and limitations, with source attribution. cv_evidence.md includes one to three one-line XYZ bullets (Accomplished X, measured by Y, by doing Z), matched to artifact/metric keys. Only produce achievement language for successfully measured independent runs; otherwise mark as TARGET / NOT YET VERIFIED. The original CV numbers are reference benchmarks only. Do not assert a prior internship, organization deployment or savings.

### Mandatory completion sequence

1. Create repository tree, README with setup/commands, config, .gitignore, STATUS.md, small deterministic fixtures; implement testable modules before UI.
2. Write tests for normal + edge cases before/alongside module implementation; run fixture tests and fix regressions.
3. Implement data adapter and schema checks; acquire real public data where required, generate manifest, validate counts. If source absent, continue fixture development but mark the corresponding experiment blocked.
4. Implement reference/baseline then improved approach; run verification gate; save raw metrics and charts.
5. Connect UI only to tested interfaces; test empty input/error states, restart persistence, and sample workflow. No UI hard-coded figures.
6. Run complete command suite from clean checkout/environment; generate results and evidence; report exact commands, failures, and limitations. No success claim based solely on compiling or model fit.

**Python setup** (omit for C++): `python -m venv .venv`; Windows PowerShell `.\.venv\Scripts\Activate.ps1` or run `.\.venv\Scripts\python.exe` directly; Linux/macOS `source .venv/bin/activate`; `python -m pip install -r requirements.txt`; `python -m pytest -q`. UI via `python -m streamlit run app.py --server.address 127.0.0.1`. Do not expose the local server publicly.



## 2. Stack and integration

Python 3.11, pandas==2.2.3, numpy==1.26.4, streamlit==1.40.2, plotly==5.24.1, pytest==8.3.4. SQL: Python sqlite3 built-in, SQL scripts stored in sql/ and parameterized. Python handles ingestion/validation, SQLite persists tables/views; Streamlit/Plotly local BI interface (5 pages via sidebar). No separate server, paid API or cloud. SQLite foreign_keys=ON, WAL, batch transactions, indexes on joins. Use integer cents for money (Decimal converted once); SQL sums exact, divide by 100 for display. Public synthetic data only; no private identifiable data or individual health decisions.

Optional Windows Power BI Desktop free local authoring: export star-schema tables and DAX instructions (section 9); no paid Power BI Service or Tableau license. Do not claim Power BI or Tableau use until actual .pbix/.twb manually created and verified. Default is SQLite + Streamlit, fully coded and portable.

## 3. Data and required mapping

Official [CMS Medicare Claims Synthetic Public Use Files](https://www.cms.gov/data-research/statistics-trends-and-reports/medicare-claims-synthetic-public-use-files). Use **DE-SynPUF 2008–2010, sample 1 consistently**, [data user guide](https://www.cms.gov/research-statistics-data-and-systems/downloadable-public-use-files/synpufs/downloads/synpuf_dug.pdf). On source page download 2008, 2009, 2010 beneficiary summaries and pooled 2008–2010 inpatient/outpatient claims for sample 1. Manual download allowed. Do not mix different sample numbers or use newer RIF schema silently. Extract required CSVs into data/raw/; map names via config. Read CMS use-data disclaimer, record access/terms, source/date/hashes. Default all 5 files, stream chunks 50k. Optional --max-claim-rows (per source) with explicit partial coverage banner; no claims of full population.

Expected file basenames (actual case/extension may differ):
- DE1_0_2008_Beneficiary_Summary_File_Sample_1.csv and 2009, 2010 equivalents
- DE1_0_2008_to_2010_Inpatient_Claims_Sample_1.csv
- DE1_0_2008_to_2010_Outpatient_Claims_Sample_1.csv

| Source | Canonical field |
|---|---|
| DESYNPUF_ID | beneficiary_id TEXT (preserve leading zeros, trim only) |
| year from beneficiary filename | coverage_year INTEGER |
| BENE_BIRTH_DT | birth_date ISO date nullable |
| BENE_SEX_IDENT_CD | sex_code TEXT nullable, decode only per verified dictionary |
| SP_STATE_CODE | state_code TEXT nullable |
| BENE_HI_CVRAGE_TOT_MONS, BENE_SMI_CVRAGE_TOT_MONS | part_a_months, part_b_months integer [0,12] nullable |
| CLM_ID | claim_id TEXT |
| SEGMENT | segment TEXT |
| CLM_FROM_DT, CLM_THRU_DT | start_date, end_date ISO dates |
| CLM_PMT_AMT | payment_cents signed INTEGER |
| PRVDR_NUM | provider_id TEXT nullable |
| ICD9_DGNS_CD_1 | primary_dx_code TEXT nullable |
| file type | claim_type inpatient/outpatient |

Read dtype=str, explicit YYYYMMDD parse, reject nonblank invalid dates, distinguish missing versus invalid. Decimal(str(value))×100 exact cents; invalid/non-cent values flagged. Negative payments may represent adjustments, preserve unless source says invalid. Attribute cross-year claim to start_year for join. Natural key (claim_type,claim_id,segment); claim ID can span multiple segments. Verify record vs claim payment semantics against user guide; report distinct claim IDs separately from segment records. Default payment measure "sum of accepted claim segment records' payment amount"; do not interpret as unique claim total if claim amounts may repeat across segments. Report counts of multi-segment IDs. Never sum beneficiary reimbursements into claim payments. Source lacks premiums/denials so do NOT invent loss ratio, approval rate or premium growth.

## 4. Repository & database

```text
insurance-bi/
 README.md STATUS.md requirements.txt config.json .gitignore
 data/raw/ data/processed/ tests/fixtures/
 sql/001_schema.sql 002_indexes.sql 003_views.sql
 sql/kpis/overview.sql claims.sql segmentation.sql expenditure.sql quality.sql
 src/__init__.py src/io.py src/staging.py src/quality.py src/warehouse.py
 src/kpis.py src/export.py src/report.py src/cli.py
 app.py
 dashboard/overview.py claims.py segmentation.py expenditure.py quality.py
 tests/test_staging.py test_quality.py test_warehouse.py test_kpis.py test_filters.py test_cli.py
 docs/data_dictionary.md docs/kpi_dictionary.md docs/power_bi.md
 outputs/runs/<id>/
```
config.json:
```json
{"seed":42,"years":[2008,2009,2010],"sample":1,"chunk_size":50000,"max_claim_rows":0,"outlier_iqr_multiplier":1.5,"min_group_outlier_n":30,"dashboard_min_group_n":10,"required_beneficiary_columns":["beneficiary_id","coverage_year"],"required_claim_columns":["claim_id","segment","beneficiary_id","start_date","end_date","payment_cents","claim_type"]}
```

SQL 001_schema.sql tables:
- source_loads(load_id PK, file_name, sha256 UNIQUE, source_type, year, rows_read, loaded_at). Separate DB per run; idempotent same file.
- stg_beneficiary(raw_row_id INTEGER PK, load_id FK, selected raw columns TEXT, parsed normalized fields, parse flags); stg_claim equivalent. Raw source immutable.
- dim_beneficiary_year(beneficiary_id,coverage_year,birth_date,sex_code,state_code,part_a_months,part_b_months, PRIMARY KEY(beneficiary_id,coverage_year)).
- fact_claim_segment(claim_type,claim_id,segment,beneficiary_id,coverage_year,start_date,end_date,payment_cents,provider_id,primary_dx_code,source_row_id, PRIMARY KEY(claim_type,claim_id,segment), FOREIGN KEY(beneficiary_id,coverage_year) REFERENCES dim_beneficiary_year).
- dq_issue(issue_id PK,table_name,source_row_id,rule_id,dimension,severity,detail); details exclude raw identifiers.
- dq_metric(table_name,dimension,rule_id,numerator,denominator,rate_pct,notes); dq_quarantine(table_name,source_row_id,rule_id).
Indexes fact_claim_segment(coverage_year,start_date,claim_type), (beneficiary_id,coverage_year), (provider_id); dim_beneficiary_year(coverage_year,state_code,sex_code), dq_issue(dimension,rule_id).
Views vw_claims_enriched (fact→dim join on BOTH id and year; age at claim date with actual birthday comparison; bins <18,18–44,45–64,65–74,75–84,85+,Unknown; duration_days=JULIANDAY(end)-JULIANDAY(start), 0 same-day, not clinical length of stay), vw_beneficiary_year one record per annual coverage. Money cents canonical, dollars only presentation. All filters SQL bound values; no untrusted identifiers. Foreign keys normalized only; staging intentionally may contain invalid records.

## 5. Exact pipeline and six indicators

### Gate A — stage

discover_inputs(config) verifies all 5 files, years/sample, headers; parse_date/parse_cents return value, missing flag, error flag. load_staging(iterable,db) batch parameterized inserts per transaction; record rows/read/parse failures, SHA. On re-loading identical hash, no double insert. Missing required file/column -> fail with instruction; optional fields absent -> null with logged warning. Fixture creates 30 fictional synthetic persons ×3 years and 100 valid claims plus deliberate exact/conflicting duplicates, orphan, missing date, malformed amount/date, end<start, negative adjustment, multi-segment and extreme payment. Save independently specified expected fixture counts.

### Gate B — quality profiling

Measure on staged original records before cleanup, not just accepted ones. Each rule generates affected row IDs, issue severity (error excludes, warning/information keeps if safe), table, denominator, numerator and rate. Per dimension rate = distinct affected eligible rows / distinct eligible rows, don't sum overlapping issue counts; if not assessed denom=0 and rate null. Uniqueness also report surplus/eligible and group counts. Six required dimensions:

1. **Completeness:** per required field blank/null count/raw rows; table-level any required missing/raw rows. Optional missing separately. Nonblank malformed goes to validity. Reject incomplete required fields.
2. **Uniqueness:** complete-key duplicate groups; surplus = sum(max(n-1,0))/eligible rows. Identical groups retain lowest raw_row_id, quarantine surplus; conflicting values quarantine ALL group rows. Record group affected, surplus, excluded separately. Multiple segments allowed.
3. **Validity:** nonblank invalid dates/amounts, coverage months outside 0..12, coverage years outside selection, malformed identifiers, code outside *verified* dictionary (if unknown, mark not assessed). Negative payment informational unless docs say invalid; invalid required parse excludes. Optional invalid value normalized null and logged; no silent clipping.
4. **Consistency:** end<start, linked birth_date later than claim end, age>120 flagged; only eligible where fields parsed. Reject impossible chronology. Start-year attribution explicit; cross-year claim valid. Invalid optional birth date becomes null warning; do not infer anything clinical.
5. **Referential integrity:** claim (beneficiary_id,start_year) missing accepted dim key. Eligible parsed keys and dates; orphan count/eligible, quarantine orphan. Never silently inner-join away records.
6. **Outlier monitoring:** by claim_type, Q1/Q3 on valid deduped linked payments; if >=30 and IQR>0 flag payment outside [Q1-1.5*IQR,Q3+1.5*IQR]; otherwise rate N/A. Denominator assessed records. Keep outliers; investigative signal not fraud or actual error. Negative amounts monitored separately.

Load accepted beneficiaries first, then accepted claims, normalized keys unique, FKs enforced. Excluded = distinct union of severe-issue source_row_ids. Audit raw=accepted+excluded per source, optional corrections separately, exact eligible cents sum reconciliation. Unknown/nonparseable amounts excluded and counted, not imputed. Integrity checks PRAGMA integrity_check=ok and foreign_key_check empty.

### Gate C — SQL KPI contracts

Use typed filter object (years/date window/claim type/state/age), whitelist, bound params. Date range half-open [start,end_exclusive]. Align beneficiary denominator with same year/state and sex/age definition where possible; if not aligned hide ratio. Beneficiary KPIs use dim grain; claim metrics fact/enriched. Never add distinct counts from groups when totals overlap. Define at least 16 substantive metrics:
- distinct beneficiaries; beneficiary-years COUNT(*) dim; claim segments COUNT(*) fact; distinct claims distinct pair(type,id); claiming beneficiaries; claiming beneficiary-years.
- record payment USD SUM(payment_cents)/100.0; mean payment per segment; median exact via ordered SQL/window or bounded pandas; counts zero payments, negative adjustments; distinct nonnull providers.
- segments per beneficiary-year and claims per beneficiary-year under aligned filters; claiming beneficiary-year share. For claim type filter denominator is eligible beneficiaries, clearly label.
- monthly segments, monthly record payments; YoY growth only comparable full years and prev>0; otherwise null. Service mix shares of count/payment; signed payment share may be undefined if total<=0.
- mean duration_days, payment distribution, top providers/diagnostic codes aggregated (n>=10), six quality metrics. No premium/loss/approval/fraud metric.
Cross-check fixture SQL totals against independently enumerated expected cents/counts, reconcile joins row count, compare sample pandas grouping with SQL. Empty filter returns zero counts, null rates/means. Export kpi_definitions.json mapping name, SQL formula, units, denominator, applicability and source.

## 6. Five dashboard pages (mandatory)

Streamlit loads selected completed run warehouse read-only (sqlite URI mode=ro); sidebar run, year/date range/type/state filters; cache read results keyed run/filter; synthetic data banner prominently. At least two meaningful charts and a table per page, actual calculated cards.

1. **Executive Overview:** beneficiary-years, distinct people, segments & unique claims, record payments, mean segment payment; monthly trend + service mix; full-year YoY only. Distinguish annual enrollment from persons.
2. **Claims Analysis:** payment amount histogram with fixed bins, inpatient/outpatient count/cost/duration, zero/negative adjustment count, aggregated top provider codes. No fake fraud/approvals.
3. **Beneficiary Segmentation:** age/sex/state group counts, record payments by age group and claims utilization; show unknown category, suppress groups n<10, enrollment age year-end vs claim-age explicitly distinguish. No individual record display.
4. **Expenditure:** monthly record payments and YoY, service group share, code/provider aggregated expenditure (codes only unless verified mapping), payment distribution and signed adjustments. Filter period/type, contained in synthetic dataset only.
5. **Data Quality & Governance:** six dimension rates numerator/denom, per-rule severity/count, accepted vs quarantine, outlier rate separate from errors, source file lineage/checksums, raw vs cleaned data. Own source/table filters; date filters not appropriate to parse-invalid rows. Export only aggregate quality data.

All pages show empty/error state and definitions, filter effects, total consistent with SQL. Export current aggregate CSVs (no beneficiary IDs/raw row detail). No arbitrary SQL execution. Performance: limit displayed rows 500, aggregate in DB not UI, don't load raw tables each refresh.

## 7. CLI, artifacts and tests

```bash
python -m src.cli fixture --out tests/fixtures/generated
python -m src.cli build --mode fixture --input tests/fixtures/generated
python -m src.cli build --mode public_data --input data/raw --config config.json
python -m src.cli export --run-id RUN
python -m pytest -q
python -m streamlit run app.py --server.address 127.0.0.1
```

build orchestrates stage, quality, warehouse, KPI SQL, export/report; export reads completed DB. Outputs warehouse.sqlite, provenance.csv, row_reconciliation.csv, dq_metrics.csv, dq_issues_summary.csv, kpi_definitions.json, overview.csv, claims.csv, segmentation.csv, expenditure.csv, quality.csv, manifest/metrics/report/cv_evidence. SQLite stores synthetic IDs but don't publish DB if rights uncertain; compact summaries only. Tests:
| Gate | Required checks |
|---|---|
| Parse | exact currency conversion, negative adjustment valid, blank vs malformed, unknown codes |
| Stage | sample/year match, schema errors, idempotent ingest, count reconciliation |
| Quality | each known fixture violation flagged with correct denominator; exact/conflicting duplicates, valid segments, actual orphan, chronology, optional correction, outlier kept; overlapping exclusions counted once |
| Warehouse | unique PK/FK, cross-year join on correct annual key, no multiplicative joins, raw eligible sums exact cents |
| KPI | manual fixture expected totals, empty/zero ratio, distinct counts, age birthday and full-year YoY suppression |
| UI | five dashboards read run results, filters change values, null state, no private source details or unbounded table reads |
| End-to-end | fixture command, then all selected real synthetic files; all six dimensions measured or explicit N/A; all exports complete |

Collect timing per stage; optional time reduction study must use a manually defined repeatable comparison, not an invented estimate. Source CV numeric targets 6 dimensions and 5 dashboards confirmed solely by implemented tests/working pages, not screen mockups.

## 8. CV evidence and interview story

"I wanted to demonstrate how an analyst transforms fragmented claims and beneficiary records into auditable business information. I created a relational warehouse, profiled data quality, and implemented five KPI dashboards." After verification: "Built five interactive BI dashboards covering [N] publicly available synthetic claim segments and [K] defined KPIs using SQL, Python and Plotly." "Profiled [N] records across six quality dimensions, identifying [X] duplicate, invalid or orphan rows through auditable ETL." Claim remediation percentages only if same denominator/method reported; quarantining is not fixing source data. Explain star schema, SQL joins and grain, ETL vs ELT, uniqueness/completeness/integrity, distinct counting, denominator alignment, currency precision, data governance and synthetic data limits. No claim of insurer employment or actual patient outcomes.

## 9. Optional native Power BI handoff

Generate docs/power_bi.md and synthetic-only star CSV exports. On Windows Power BI Desktop: Get Data/Text CSV, import dim and fact (add deterministic beneficiary_year_key to both) -> one-to-many single-direction relationship from dim to fact -> date table calendar(min/max) and mark date table -> type dates Date and cents whole number -> make measures: Segments=COUNTROWS(FactClaims); Record Payment USD=DIVIDE(SUM(FactClaims[payment_cents]),100); Mean Segment Payment=DIVIDE([Record Payment USD],[Segments]); Beneficiary Years=COUNTROWS(DimBeneficiaryYear); distinct claims via concat type+id collision-safe key; DQ rate=DIVIDE(SUM(DQ[numerator]),SUM(DQ[denominator])) only single rule filter (dimension union rate from precomputed records, not rule sum). Recreate visuals from 5-page list. Verify cards against actual SQL export. Native .pbix must be saved manually and reviewed; do not fabricate binary or claim Power BI dashboard unless it genuinely works. Default remains Streamlit.


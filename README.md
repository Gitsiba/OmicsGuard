# OmicsGuard

**Catch data integrity problems before they become analysis problems.**

OmicsGuard is a lightweight, local-first Python command-line toolkit that audits
research metadata, wide omics matrices and paired-end sequencing reads using a
single JSON manifest. It produces a human-readable HTML report and a structured
JSON report suitable for workflow integration.

**Version 0.1.0 — early release.** MIT licensed. Python 3.10+. No third-party runtime
dependencies. No network calls or telemetry.

## Quick start

From a checkout, preferably in a virtual environment:

```bash
python -m venv .venv
# Linux/macOS:
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install .
omicsguard examples/clean/manifest.json --out reports/clean
omicsguard examples/problematic/manifest.json --out reports/problematic
```

Open `reports/clean/audit.html` or `reports/problematic/audit.html` in a browser.
The problematic fixture intentionally returns a nonzero exit status. Each output
directory must be new, so previous reports and inputs are not overwritten.
Both fixtures are entirely synthetic and are not actual rice research data.

## What it checks

| Input | Rules |
| --- | --- |
| Metadata CSV/TSV | Missing/duplicate headers, malformed rows, required fields, missing or duplicate sample IDs, configurable ID pattern, possible case/whitespace collisions, allowed unit labels |
| Wide omics matrix CSV/TSV | Metadata sample-set mismatches, feature ID format, duplicate feature IDs, row width, missing/nonfinite/nonnumeric measurements, optional nonnegative values |
| Paired FASTQ / FASTQ.gz | Four-line record structure, sequence/quality lengths, nucleotide and quality characters, read IDs in paired order, record counts, mate labels when present, unreadable or corrupted inputs |
| Manifest | Unknown keys, required entries, field types, regex syntax, identical mate paths, FASTQ sample assignments and reused read files |

## Configure your study

Paths are relative to the manifest directory (absolute paths also work).

```json
{
  "metadata": {
    "path": "samples.csv",
    "sample_column": "sample_id",
    "required": ["condition", "replicate", "mass_unit"],
    "units": {"mass_unit": ["mg", "g"]}
  },
  "matrices": [
    {"path": "counts.tsv", "feature_column": "gene_id",
     "feature_pattern": "Os[0-9]{2}g[0-9]{7}", "nonnegative": true},
    {"path": "metabolites.csv", "allow_missing": true}
  ],
  "fastq_pairs": [
    {"sample_id": "sample_01", "r1": "sample_01_R1.fastq.gz", "r2": "sample_01_R2.fastq.gz"}
  ]
}
```

Metadata must have one row per unique sample. Matrices must have features as rows,
with the first column containing feature IDs and remaining columns containing
sample IDs. The default comparison expects an exact match to all metadata samples.
Use a separate manifest for an assay intentionally containing a subset.

See [validation reference](docs/validation.md) for defaults and limitations.

## Workflow integration

Exit codes: **0** no errors (warnings allowed); **1** validation errors or warnings
with `--strict`; **2** invalid configuration or output failure. Reports are written
when validation completes, including failed audits. Missing/unreadable inputs
are validation errors. JSON includes a schema version, issue codes, severity,
record number and completed input counts.

## Testing

```bash
python -m pip install .
python -m unittest discover -s tests -v
```

A GitHub Actions workflow is included for Linux and Windows, Python 3.10–3.14.
Local test results do not establish that the remote matrix has passed.

## Scientific scope and privacy

This is a preflight check, **not** a replacement for FastQC, biological QC,
differential expression analysis, metabolite identification or genome annotation.
Regular expressions check identifier syntax only. Allowed units are label checks,
not unit conversion. FASTQ checks accept conventional four-line records (not
wrapped records), do not infer mate orientation, and do not calculate quality
statistics. Matrix checks retain sets of samples/features in memory; findings
are retained in memory, so heavily corrupted very large inputs may require more RAM.

No real lab data is included. Input files stay unchanged; reports may expose
sample IDs, paths and erroneous values. Review reports before sharing.

## Contribute

See [CONTRIBUTING.md](CONTRIBUTING.md) and [ROADMAP.md](ROADMAP.md).
Report problems using synthetic reproductions; do not submit confidential samples.

## License

[MIT](LICENSE).

## Example output

Generated HTML reports: [clean fixture](docs/demo/clean.html) and
[problematic fixture](docs/demo/problematic.html). Download and open the HTML
files locally. [Example JSON findings](docs/demo/problematic.json).

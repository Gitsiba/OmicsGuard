# Validation reference

## Metadata

CSV unless filename ends in .tsv; UTF-8 with optional BOM. Header labels must
be unique and not padded. Default sample column: sample_id. Default sample ID
pattern: [A-Za-z0-9][A-Za-z0-9_.-]* (full match). Required and units columns
must exist and be non-missing; unit comparisons are exact and case-sensitive.
Blank values, NA, N/A, null and NaN (case-insensitive after stripping) are
treated as missing. Exact duplicate IDs are errors, case/whitespace variants
produce a review warning. IDs are never silently normalized.

## Matrices

First column default: feature_id. Remaining headers are sample IDs, compared
as exact strings to metadata. Feature pattern optional; missing and duplicate
IDs are errors. Measurements must parse as finite floating-point values unless
missing values are explicitly allowed. Negative values are permitted by default
for transformations such as log ratios; set nonnegative for count-like data.
This does not enforce integers, count normalization, units or biological ranges.
Feature ID patterns are not database lookups.

## Sequencing

Pairs are compared in streaming order, stripping /1 or /2 from identifiers
and recognizing CASAVA mate labels when provided. Unequal counts and mismatched
IDs are errors. Checks do not verify read uniqueness, alignment, adapter content,
GC bias, or Phred encoding beyond printable ASCII. Gzip errors are reported during
iteration. Multiple files for a sample may be expected for different lanes;
the repeated sample assignment is a warning. No requirement that all metadata
samples have FASTQ files. No interleaved, single-end, wrapped FASTQ or BAM support.

## Reports

One issue per failed check (some grouped findings list multiple IDs).
Record numbers are logical CSV records (header = 1), or one-based FASTQ
records, not necessarily physical lines. A failed file read can prevent
completion counts for that input. When sample IDs cannot be reconstructed,
matrix sample comparison is skipped with a warning. A pass means only that
configured structural checks did not find issues. Input paths and offending
values are included for troubleshooting; use trusted manifests and review
reports before sharing. No automatic corrections are performed.

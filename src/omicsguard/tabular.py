"""CSV/TSV metadata and wide omics matrix checks."""
import csv
import math
import re
from collections import Counter
from pathlib import Path


def blank(value):
    return value.strip().casefold() in {"", "na", "n/a", "null", "nan"}


def rows(path):
    path = Path(path)
    delimiter = "\t" if path.suffix.lower() == ".tsv" else ","
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle, delimiter=delimiter, strict=True)
        yield from enumerate(reader, 1)


def header_check(header, path, audit):
    if not header or any(not h or h != h.strip() for h in header):
        audit.add("INVALID_HEADER", path, "Blank or whitespace-padded column name.", 1)
        return False
    duplicates = [h for h, n in Counter(header).items() if n > 1]
    if duplicates:
        audit.add("DUPLICATE_HEADER", path, f"Repeated columns: {duplicates}", 1)
        return False
    return True


def check_metadata(path, audit, sample_column="sample_id", required=(),
                   id_pattern=r"[A-Za-z0-9][A-Za-z0-9_.-]*", units=None):
    pattern = re.compile(id_pattern)
    units = units or {}
    expected = {sample_column, *required, *units}
    stream = rows(path)
    ids = set()
    folded = {}
    count = 0
    with_errors = False
    try:
        _, header = next(stream, (1, []))
        if not header_check(header, path, audit):
            return None
        absent = expected - set(header)
        if absent:
            audit.add("MISSING_COLUMN", path, f"Missing columns: {sorted(absent)}", 1)
            return None
        for record, row in stream:
            count += 1
            if len(row) != len(header):
                audit.add("ROW_WIDTH", path, "Row length does not match header.", record)
                with_errors = True
                continue
            fields = dict(zip(header, row))
            for key in sorted(expected):
                if blank(fields[key]):
                    audit.add("MISSING_VALUE", path, f"Missing value in {key}.", record)
            sid = fields[sample_column]
            if blank(sid):
                with_errors = True
            else:
                if not pattern.fullmatch(sid):
                    audit.add("INVALID_SAMPLE_ID", path, f"Invalid sample ID: {sid!r}", record)
                if sid in ids:
                    audit.add("DUPLICATE_SAMPLE_ID", path, f"Repeated sample ID: {sid!r}", record)
                normalized = sid.strip().casefold()
                if normalized in folded and folded[normalized] != sid:
                    audit.add("POSSIBLE_ID_COLLISION", path,
                              f"{sid!r} resembles {folded[normalized]!r}; review manually.",
                              record, "warning")
                folded.setdefault(normalized, sid)
                ids.add(sid)
            for column, allowed in units.items():
                if not blank(fields[column]) and fields[column] not in allowed:
                    audit.add("UNEXPECTED_UNIT", path,
                              f"{column}={fields[column]!r}; expected one of {allowed}.", record)
        if count == 0:
            audit.add("EMPTY_TABLE", path, "Metadata contains no data rows.")
            with_errors = True
        audit.checks[str(path)] = {"type": "metadata", "rows": count, "unique_samples": len(ids)}
        return None if with_errors else ids
    finally:
        stream.close()


def check_matrix(path, audit, sample_ids, feature_column="feature_id",
                 feature_pattern=None, allow_missing=False, nonnegative=False):
    pattern = re.compile(feature_pattern) if feature_pattern else None
    stream = rows(path)
    features = set()
    count = 0
    try:
        _, header = next(stream, (1, []))
        if not header_check(header, path, audit):
            return
        if len(header) < 2 or header[0] != feature_column:
            audit.add("MATRIX_HEADER", path, f"First column must be {feature_column!r}, followed by samples.", 1)
            return
        samples = set(header[1:])
        if sample_ids is None:
            audit.add("SAMPLE_COMPARISON_SKIPPED", path,
                      "Metadata sample set unavailable or incomplete.", severity="warning")
        else:
            for code, values in (("MISSING_MATRIX_SAMPLE", sample_ids - samples),
                                 ("UNEXPECTED_MATRIX_SAMPLE", samples - sample_ids)):
                if values:
                    audit.add(code, path, f"Sample IDs: {sorted(values)}", 1)
        for record, row in stream:
            count += 1
            if len(row) != len(header):
                audit.add("ROW_WIDTH", path, "Row length does not match header.", record)
                continue
            fid = row[0]
            if blank(fid) or (pattern and not pattern.fullmatch(fid)):
                audit.add("INVALID_FEATURE_ID", path, f"Invalid feature ID: {fid!r}", record)
            if fid in features:
                audit.add("DUPLICATE_FEATURE_ID", path, f"Repeated feature ID: {fid!r}", record)
            features.add(fid)
            for col, value in zip(header[1:], row[1:]):
                if blank(value):
                    if not allow_missing:
                        audit.add("MISSING_MEASUREMENT", path, f"Missing value for {col}.", record)
                    continue
                try:
                    number = float(value)
                    if not math.isfinite(number) or (nonnegative and number < 0):
                        raise ValueError
                except ValueError:
                    audit.add("INVALID_MEASUREMENT", path,
                              f"Invalid numeric value for {col}: {value!r}", record)
        if not count:
            audit.add("EMPTY_TABLE", path, "Matrix contains no feature rows.")
        audit.checks[str(path)] = {"type": "matrix", "rows": count, "samples": len(samples)}
    finally:
        stream.close()

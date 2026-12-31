"""Run a manifest-defined audit without modifying input data."""
import csv
import zlib
from pathlib import Path

from .config import load_manifest
from .fastq import check_pair
from .models import Audit
from .tabular import check_metadata, check_matrix


def run_audit(manifest):
    manifest = Path(manifest)
    config = load_manifest(manifest)
    result = Audit()

    def resolve(path):
        return manifest.parent / path

    def safe(source, fn, *args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except (OSError, UnicodeError, EOFError, csv.Error, zlib.error) as exc:
            result.add("INPUT_READ_ERROR", source, str(exc))
            return None

    metadata = dict(config["metadata"])
    path = resolve(metadata.pop("path"))
    ids = safe(path, check_metadata, path, result, **metadata)
    for item in config.get("matrices", []):
        matrix = dict(item)
        path = resolve(matrix.pop("path"))
        safe(path, check_matrix, path, result, ids, **matrix)
    assigned = set()
    used_reads = {}
    for pair in config.get("fastq_pairs", []):
        sid = pair["sample_id"]
        if ids is not None and sid not in ids:
            result.add("UNKNOWN_FASTQ_SAMPLE", manifest, f"FASTQ sample {sid!r} absent from metadata.")
        if sid in assigned:
            result.add("REPEATED_FASTQ_SAMPLE", manifest,
                       f"Multiple pairs for {sid!r}; confirm lanes/technical replicates.", severity="warning")
        assigned.add(sid)
        r1, r2 = resolve(pair["r1"]), resolve(pair["r2"])
        for read in (r1, r2):
            canonical = read.resolve()
            if canonical in used_reads:
                result.add("REUSED_FASTQ_FILE", read, f"Also assigned to {used_reads[canonical]!r}.")
            used_reads[canonical] = sid
        safe(f"{r1} | {r2}", check_pair, r1, r2, result)
    return result

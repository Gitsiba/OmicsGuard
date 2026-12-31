"""Validate manifest shape before opening any research data."""
import json
import re
from pathlib import Path


class ConfigError(ValueError):
    pass


def obj(value, allowed, required, label):
    if not isinstance(value, dict):
        raise ConfigError(f"{label} must be an object")
    unknown = set(value) - set(allowed)
    absent = set(required) - set(value)
    if unknown or absent:
        raise ConfigError(f"{label}: unknown keys {sorted(unknown)}, missing keys {sorted(absent)}")
    return value


def string(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"{label} must be a nonempty string")
    return value


def strings(value, label):
    if not isinstance(value, list):
        raise ConfigError(f"{label} must be an array of strings")
    return [string(v, label) for v in value]


def regex(value, label):
    string(value, label)
    try:
        re.compile(value)
    except re.error as exc:
        raise ConfigError(f"{label}: {exc}") from exc


def load_manifest(path):
    path = Path(path)
    config = json.loads(path.read_text(encoding="utf-8"))
    obj(config, ["metadata", "matrices", "fastq_pairs"], ["metadata"], "manifest")
    m = obj(config["metadata"], ["path", "sample_column", "required", "id_pattern", "units"],
            ["path"], "metadata")
    string(m["path"], "metadata.path")
    if "sample_column" in m:
        string(m["sample_column"], "sample_column")
    if "required" in m:
        strings(m["required"], "required")
    if "id_pattern" in m:
        regex(m["id_pattern"], "id_pattern")
    if "units" in m:
        if not isinstance(m["units"], dict):
            raise ConfigError("units must map columns to allowed strings")
        for column, values in m["units"].items():
            string(column, "unit column")
            if not strings(values, "allowed units"):
                raise ConfigError("allowed units cannot be empty")
    for key in ("matrices", "fastq_pairs"):
        if not isinstance(config.get(key, []), list):
            raise ConfigError(f"{key} must be an array")
    for matrix in config.get("matrices", []):
        obj(matrix, ["path", "feature_column", "feature_pattern", "allow_missing", "nonnegative"],
            ["path"], "matrix")
        string(matrix["path"], "matrix.path")
        if "feature_column" in matrix:
            string(matrix["feature_column"], "feature_column")
        if "feature_pattern" in matrix:
            regex(matrix["feature_pattern"], "feature_pattern")
        for key in ("allow_missing", "nonnegative"):
            if key in matrix and not isinstance(matrix[key], bool):
                raise ConfigError(f"{key} must be boolean")
    for pair in config.get("fastq_pairs", []):
        obj(pair, ["sample_id", "r1", "r2"], ["sample_id", "r1", "r2"], "FASTQ pair")
        for key in ("sample_id", "r1", "r2"):
            string(pair[key], key)
        if (path.parent / pair["r1"]).resolve() == (path.parent / pair["r2"]).resolve():
            raise ConfigError("FASTQ mates must be distinct paths")
    return config

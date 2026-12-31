import gzip
import json
import tempfile
import unittest
from pathlib import Path

from omicsguard.audit import run_audit
from omicsguard.cli import main
from omicsguard.config import ConfigError, load_manifest
from omicsguard.fastq import check_pair
from omicsguard.models import Audit
from omicsguard.report import html_report, write_reports
from omicsguard.tabular import check_matrix, check_metadata

ROOT = Path(__file__).resolve().parents[1]


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def file(self, name, content):
        path = self.root / name
        path.write_text(content, encoding="utf-8")
        return path

    def codes(self, a):
        return {i.code for i in a.issues}

    def test_clean_example(self):
        a = run_audit(ROOT / "examples/clean/manifest.json")
        self.assertEqual(a.as_dict()["status"], "pass")
        self.assertEqual(len(a.checks), 4)

    def test_faulty_example(self):
        a = run_audit(ROOT / "examples/problematic/manifest.json")
        expected = {"DUPLICATE_SAMPLE_ID", "MISSING_VALUE", "UNEXPECTED_UNIT",
                    "POSSIBLE_ID_COLLISION", "INVALID_SAMPLE_ID", "MISSING_MATRIX_SAMPLE",
                    "UNEXPECTED_MATRIX_SAMPLE", "INVALID_MEASUREMENT", "MISSING_MEASUREMENT",
                    "DUPLICATE_FEATURE_ID", "INVALID_FEATURE_ID", "FASTQ_PAIR_ID",
                    "FASTQ_LENGTH", "FASTQ_PAIR_COUNT"}
        self.assertTrue(expected <= self.codes(a), expected - self.codes(a))

    def test_metadata_missing_header(self):
        a = Audit()
        self.assertIsNone(check_metadata(self.file("m.csv", "other\na\n"), a))
        self.assertIn("MISSING_COLUMN", self.codes(a))

    def test_duplicate_header(self):
        a = Audit()
        check_metadata(self.file("m.csv", "sample_id,sample_id\na,b\n"), a)
        self.assertIn("DUPLICATE_HEADER", self.codes(a))

    def test_empty_metadata(self):
        a = Audit()
        check_metadata(self.file("m.csv", "sample_id\n"), a)
        self.assertIn("EMPTY_TABLE", self.codes(a))

    def test_ragged_metadata(self):
        a = Audit()
        self.assertIsNone(check_metadata(self.file("m.csv", "sample_id,x\na\n"), a))
        self.assertIn("ROW_WIDTH", self.codes(a))

    def test_missing_sample(self):
        a = Audit()
        self.assertIsNone(check_metadata(self.file("m.csv", "sample_id,x\nNA,1\n"), a))
        self.assertIn("MISSING_VALUE", self.codes(a))

    def test_matrix_nonfinite(self):
        a = Audit()
        check_matrix(self.file("x.csv", "feature_id,a\ng,inf\n"), a, {"a"})
        self.assertIn("INVALID_MEASUREMENT", self.codes(a))

    def test_signed_values_and_missing_allowed(self):
        a = Audit()
        check_matrix(self.file("x.csv", "feature_id,a,b\ng,-1,NA\n"), a, {"a", "b"}, allow_missing=True)
        self.assertEqual(a.errors, 0)

    def test_matrix_bad_header(self):
        a = Audit()
        check_matrix(self.file("x.csv", "wrong,a\ng,2\n"), a, {"a"})
        self.assertIn("MATRIX_HEADER", self.codes(a))

    def test_matrix_skipped_comparison(self):
        a = Audit()
        check_matrix(self.file("x.csv", "feature_id,a\ng,2\n"), a, None)
        self.assertEqual(a.warnings, 1)

    def test_empty_matrix(self):
        a = Audit()
        check_matrix(self.file("x.csv", "feature_id,a\n"), a, {"a"})
        self.assertIn("EMPTY_TABLE", self.codes(a))

    def test_fastq_gzip_casava(self):
        a = Audit()
        for mate in (1, 2):
            with gzip.open(self.root / f"r{mate}.fastq.gz", "wt", encoding="ascii") as f:
                f.write(f"@abc {mate}:N:0:TAG\nACGT\n+\nIIII\n")
        check_pair(self.root / "r1.fastq.gz", self.root / "r2.fastq.gz", a)
        self.assertEqual(a.errors, 0)

    def test_fastq_truncation(self):
        a = Audit()
        check_pair(self.file("a.fq", "@x/1\nAC\n+\n"), self.file("b.fq", "@x/2\nAC\n+\nII\n"), a)
        self.assertTrue({"TRUNCATED_FASTQ", "FASTQ_PAIR_COUNT", "EMPTY_FASTQ"} <= self.codes(a))

    def test_fastq_wrong_mate_and_base(self):
        a = Audit()
        check_pair(self.file("a.fq", "@x/2\nAX\n+\nI \n"), self.file("b.fq", "@x/2\nAC\n+\nII\n"), a)
        self.assertTrue({"FASTQ_MATE_LABEL", "FASTQ_SEQUENCE", "FASTQ_QUALITY"} <= self.codes(a))

    def test_corrupted_gzip(self):
        self.file("metadata.csv", "sample_id\na\n")
        (self.root / "a.gz").write_bytes(b"not gzip")
        self.file("b.fq", "@x/2\nAC\n+\nII\n")
        p = self.file("manifest.json", json.dumps({"metadata":{"path":"metadata.csv"},
                      "fastq_pairs":[{"sample_id":"a","r1":"a.gz","r2":"b.fq"}]}))
        self.assertIn("INPUT_READ_ERROR", self.codes(run_audit(p)))

    def test_missing_input(self):
        p = self.file("m.json", '{"metadata":{"path":"missing.csv"}}')
        self.assertIn("INPUT_READ_ERROR", self.codes(run_audit(p)))

    def test_invalid_config(self):
        for data in ({}, {"metadata":{"path":"a","id_pattern":"["}},
                     {"metadata":{"path":"a"},"matrices":[{"path":"b","nonnegative":"yes"}]},
                     {"metadata":{"path":"a","typo":1}}):
            with self.subTest(data=data), self.assertRaises(ConfigError):
                load_manifest(self.file("m.json", json.dumps(data)))

    def test_identical_mates(self):
        p = self.file("m.json", '{"metadata":{"path":"a"},"fastq_pairs":[{"sample_id":"a","r1":"x","r2":"./x"}]}')
        with self.assertRaises(ConfigError):
            load_manifest(p)

    def test_unknown_fastq_sample(self):
        self.file("m.csv", "sample_id\na\n")
        self.file("r1.fq", "@x/1\nAC\n+\nII\n")
        self.file("r2.fq", "@x/2\nAC\n+\nII\n")
        p = self.file("m.json", '{"metadata":{"path":"m.csv"},"fastq_pairs":[{"sample_id":"b","r1":"r1.fq","r2":"r2.fq"}]}')
        self.assertIn("UNKNOWN_FASTQ_SAMPLE", self.codes(run_audit(p)))

    def test_report_escapes_input(self):
        a = Audit()
        a.add("TEST", "<script>alert(1)</script>", "<img onerror=test>")
        report = html_report(a.as_dict())
        self.assertNotIn("<script>", report)
        self.assertIn("&lt;img", report)

    def test_report_refuses_overwrite(self):
        a = Audit()
        out = self.root / "out"
        write_reports(a, out)
        with self.assertRaises(FileExistsError):
            write_reports(a, out)
        self.assertEqual(json.loads((out / "audit.json").read_text())["status"], "pass")

    def test_cli_codes(self):
        self.assertEqual(main([str(ROOT / "examples/clean/manifest.json"), "--out", str(self.root / "ok")]), 0)
        self.assertEqual(main([str(ROOT / "examples/problematic/manifest.json"), "--out", str(self.root / "bad")]), 1)
        self.assertEqual(main([str(self.root / "missing.json"), "--out", str(self.root / "missing")]), 2)

    def test_strict_warnings(self):
        self.file("m.csv", "sample_id\na\nA\n")
        p = self.file("m.json", '{"metadata":{"path":"m.csv"}}')
        self.assertEqual(main([str(p), "--out", str(self.root / "normal")]), 0)
        self.assertEqual(main([str(p), "--out", str(self.root / "strict"), "--strict"]), 1)

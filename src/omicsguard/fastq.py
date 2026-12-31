"""Streaming checks for conventional unwrapped four-line FASTQ files."""
import gzip
from itertools import zip_longest


def open_fastq(path):
    opener = gzip.open if str(path).lower().endswith(".gz") else open
    return opener(path, "rt", encoding="ascii", newline=None)


def records(path, audit, expected_mate):
    with open_fastq(path) as handle:
        number = 0
        while True:
            header = handle.readline()
            if not header:
                return
            number += 1
            lines = [handle.readline() for _ in range(3)]
            if not all(lines):
                audit.add("TRUNCATED_FASTQ", path, "Incomplete four-line record.", number)
                return
            header, seq, plus, quality = [line.rstrip("\r\n") for line in [header, *lines]]
            tokens = header[1:].split() if header.startswith("@") else []
            if not tokens or not plus.startswith("+"):
                audit.add("FASTQ_STRUCTURE", path, "Expected @ identifier and + separator.", number)
            if not seq or any(base.upper() not in "ACGTRYSWKMBDHVN" for base in seq):
                audit.add("FASTQ_SEQUENCE", path, "Empty or non-IUPAC nucleotide sequence.", number)
            if len(seq) != len(quality):
                audit.add("FASTQ_LENGTH", path, "Sequence and quality lengths differ.", number)
            if any(not 33 <= ord(c) <= 126 for c in quality):
                audit.add("FASTQ_QUALITY", path, "Quality character outside printable Phred range.", number)
            ident = tokens[0] if tokens else None
            if ident:
                mate = ident[-1] if ident.endswith(("/1", "/2")) else None
                if mate:
                    ident = ident[:-2]
                casava = tokens[1][0] if len(tokens) > 1 and tokens[1].startswith(("1:", "2:")) else None
                if (mate and mate != expected_mate) or (casava and casava != expected_mate):
                    audit.add("FASTQ_MATE_LABEL", path, f"Expected mate {expected_mate}.", number)
                if not ident:
                    audit.add("FASTQ_STRUCTURE", path, "Empty read identifier.", number)
                    ident = None
            yield ident


def check_pair(r1, r2, audit):
    sentinel = object()
    a, b = records(r1, audit, "1"), records(r2, audit, "2")
    n1 = n2 = 0
    source = f"{r1} | {r2}"
    try:
        for number, (left, right) in enumerate(zip_longest(a, b, fillvalue=sentinel), 1):
            n1 += left is not sentinel
            n2 += right is not sentinel
            if left is sentinel or right is sentinel:
                continue
            if left is not None and right is not None and left != right:
                audit.add("FASTQ_PAIR_ID", source, f"Read identifiers differ: {left!r}, {right!r}.", number)
    finally:
        a.close()
        b.close()
    if n1 != n2:
        audit.add("FASTQ_PAIR_COUNT", source, f"Record counts differ: {n1} vs {n2}.")
    if min(n1, n2) == 0:
        audit.add("EMPTY_FASTQ", source, "At least one mate contains no complete records.")
    audit.checks[source] = {"type": "fastq_pair", "r1_records": n1, "r2_records": n2}

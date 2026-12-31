"""Shared validation result model."""
from dataclasses import asdict, dataclass, field


@dataclass(frozen=True)
class Issue:
    severity: str
    code: str
    source: str
    message: str
    record: int | None = None


@dataclass
class Audit:
    issues: list[Issue] = field(default_factory=list)
    checks: dict[str, dict] = field(default_factory=dict)

    def add(self, code, source, message, record=None, severity="error"):
        self.issues.append(Issue(severity, code, str(source), message, record))

    @property
    def errors(self):
        return sum(i.severity == "error" for i in self.issues)

    @property
    def warnings(self):
        return sum(i.severity == "warning" for i in self.issues)

    def as_dict(self):
        return {"schema_version": 1, "status": "fail" if self.errors else
                "warning" if self.warnings else "pass",
                "errors": self.errors, "warnings": self.warnings,
                "checks": self.checks, "issues": [asdict(i) for i in self.issues]}

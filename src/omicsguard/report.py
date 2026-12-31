"""Machine-readable JSON and standalone, escaped HTML audit reports."""
import json
from html import escape
from pathlib import Path


def html_report(data):
    esc = lambda value: escape(str(value), quote=True)
    status = data["status"]
    checks = "".join(
        f"<tr><td>{esc(source)}</td><td>{esc(details['type'])}</td>"
        f"<td>{esc(', '.join(f'{k}: {v}' for k, v in details.items() if k != 'type'))}</td></tr>"
        for source, details in data["checks"].items()
    ) or '<tr><td colspan="3">No checks completed.</td></tr>'
    issues = "".join(
        f"<tr><td>{esc(i['severity'])}</td><td><code>{esc(i['code'])}</code></td>"
        f"<td>{esc(i['source'])}</td><td>{esc(i['record'] if i['record'] is not None else '—')}</td>"
        f"<td>{esc(i['message'])}</td></tr>" for i in data["issues"]
    ) or '<tr><td colspan="5">No issues detected by configured checks.</td></tr>'
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>OmicsGuard audit</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#f4f7f9;color:#173042;font:16px/1.55 system-ui,sans-serif}}
main{{max-width:1200px;margin:auto;padding:36px 20px}}h1{{margin:0;font-size:2.5rem}}h2{{margin-top:32px}}
header{{background:#123d4a;color:white;padding:30px;border-radius:16px}}.subtitle{{color:#d4e7e9}}
.stats{{display:flex;gap:12px;flex-wrap:wrap;margin:22px 0}}.stat{{flex:1;min-width:140px;background:white;border:1px solid #d7e2e8;border-radius:12px;padding:18px}}
.stat strong{{display:block;font-size:2rem}}.fail{{color:#b42318}}.pass{{color:#08724b}}.warning{{color:#985300}}
.table{{overflow:auto;background:white;border-radius:12px;border:1px solid #d7e2e8}}table{{border-collapse:collapse;width:100%;text-align:left}}
th,td{{padding:12px;vertical-align:top;border-bottom:1px solid #e2e9ed;overflow-wrap:anywhere}}th{{background:#e4edf1}}code{{font-size:.85rem}}
footer{{margin-top:36px;color:#4c6471;font-size:.9rem}}
</style></head><body><main><header><h1>OmicsGuard</h1><div class="subtitle">Research data validation · v0.1.0</div></header>
<div class="stats"><div class="stat">Audit status<strong class="{esc(status)}">{esc(status.upper())}</strong></div>
<div class="stat">Errors<strong class="fail">{data['errors']}</strong></div><div class="stat">Warnings<strong class="warning">{data['warnings']}</strong></div>
<div class="stat">Completed inputs<strong>{len(data['checks'])}</strong></div></div>
<h2>Input summary</h2><div class="table"><table><thead><tr><th>Input</th><th>Type</th><th>Counts</th></tr></thead><tbody>{checks}</tbody></table></div>
<h2>Findings</h2><div class="table"><table><thead><tr><th>Severity</th><th>Rule</th><th>Input</th><th>Record</th><th>Details</th></tr></thead><tbody>{issues}</tbody></table></div>
<footer>Local structural validation only; a passing audit does not establish biological validity. Reports may contain sample identifiers and paths. Review before sharing.</footer>
</main></body></html>"""


def write_reports(result, output):
    output = Path(output)
    data = result.as_dict()
    output.mkdir(parents=True, exist_ok=False)
    (output / "audit.json").write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (output / "audit.html").write_text(html_report(data), encoding="utf-8")

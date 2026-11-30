import json
import os
import sys
from html import escape
from urllib.parse import urlencode

from readme_blocks import render_themed_picture, replace_readme_block
from svg_theme import MONO_FONT, REPOSITORY_ROOT, Theme, wrap_in_card, write_svg_for_each_theme

LEDGER_DIRECTORY = REPOSITORY_ROOT / "ledger"
REPOSITORY = os.environ.get("GITHUB_REPOSITORY", "RamachandraKulkarni/RamachandraKulkarni")
VERIFY_COMMAND = "python3 ledger/verify_ledger.py"
TERMINAL_WIDTH = 880
TERMINAL_LINE_HEIGHT = 22
REPORT_VALUE_COLUMN_X = 140
DISPLAYED_SIGNER_COUNT = 5
SIGN_ISSUE_QUERY = urlencode(
    {"title": "ledger: sign", "body": "Press Submit new issue to sign the ledger with your GitHub login."}
)


def render_fade_in(start_second: float) -> str:
    return f'<animate attributeName="opacity" from="0" to="1" dur="0.2s" begin="{start_second:.2f}s" fill="freeze"/>'


def render_report_line(theme: Theme, report_line: str, verdict_color: str) -> str:
    # Field lines are "name<spaces>value". SVG collapses the padding, so the value gets its own column.
    field_name, _, field_value = report_line.partition("  ")
    if "" == field_value:
        return f'<tspan fill="{verdict_color}">{escape(report_line)}</tspan>'
    return (
        f'<tspan fill="{theme.muted}">{escape(field_name)}</tspan>'
        f'<tspan x="{REPORT_VALUE_COLUMN_X}" fill="{theme.text}">{escape(field_value.strip())}</tspan>'
    )


def render_terminal(theme: Theme, report_lines: list[str]) -> str:
    verdict_color = theme.accent if "INVALID" not in report_lines[-1] else theme.signal
    output_lines = "".join(
        f'<text x="32" y="{96 + line_index * TERMINAL_LINE_HEIGHT}" opacity="0">'
        f"{render_report_line(theme, report_line, verdict_color)}{render_fade_in(1.2 + line_index * 0.35)}</text>"
        for line_index, report_line in enumerate(report_lines)
    )
    body = (
        f'<text x="32" y="40" font-family="{MONO_FONT}" font-size="11.5" fill="{theme.muted}" '
        'letter-spacing="1.2">LEDGER / LIVE VERIFICATION</text>'
        '<clipPath id="typed-command"><rect x="32" y="58" width="0" height="20">'
        '<animate attributeName="width" from="0" to="400" dur="0.9s" begin="0.2s" fill="freeze"/></rect></clipPath>'
        f'<g font-family="{MONO_FONT}" font-size="13">'
        f'<text clip-path="url(#typed-command)" x="32" y="72" fill="{theme.muted}">'
        f'<tspan fill="{theme.accent}">$</tspan> {VERIFY_COMMAND}</text>{output_lines}</g>'
    )
    terminal_height = 96 + len(report_lines) * TERMINAL_LINE_HEIGHT
    return wrap_in_card(TERMINAL_WIDTH, terminal_height, theme, "Output of the ledger verification script", body)


def render_ledger_block() -> str:
    entries = [
        json.loads(entry_line)
        for entry_line in (LEDGER_DIRECTORY / "entries.jsonl").read_text(encoding="utf-8").splitlines()
        if "" != entry_line.strip()
    ]
    latest_signers = ", ".join(
        f'<a href="https://github.com/{entry["login"]}">{entry["login"]}</a>'
        for entry in reversed(entries[-DISPLAYED_SIGNER_COUNT:])
    )
    signature_summary = f"{len(entries)} signatures / latest: {latest_signers}" if entries else "No signatures yet."
    return (
        f'{render_themed_picture("ledger-terminal", "100%", "Animated output of the ledger verification script")}\n\n'
        f'<p align="center"><a href="https://github.com/{REPOSITORY}/issues/new?{SIGN_ISSUE_QUERY}">'
        f'{render_themed_picture("button-sign-ledger", "220", "Sign the ledger")}</a><br>\n'
        f"<sub>{signature_summary}</sub></p>\n"
    )


def main() -> None:
    report_lines = [report_line.rstrip() for report_line in sys.stdin.read().splitlines() if "" != report_line.strip()]
    if 0 == len(report_lines):
        raise SystemExit("Pipe the output of ledger/verify_ledger.py into this script")
    write_svg_for_each_theme("ledger-terminal", lambda theme: render_terminal(theme, report_lines))
    replace_readme_block("ledger", render_ledger_block())


if "__main__" == __name__:
    main()

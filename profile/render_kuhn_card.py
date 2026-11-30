import json
import math
import os
import urllib.error
import urllib.request

from svg_theme import MONO_FONT, SANS_FONT, Theme, wrap_in_card, write_svg_for_each_theme

DEFAULT_CHECKPOINT_URL = (
    "https://raw.githubusercontent.com/RamachandraKulkarni/RamachandraKulkarni.github.io/main/kuhn/checkpoint.json"
)
REQUEST_TIMEOUT_SECONDS = 30
CARD_WIDTH, CARD_HEIGHT = 880, 150
SPARKLINE_LEFT, SPARKLINE_WIDTH, SPARKLINE_TOP, SPARKLINE_HEIGHT = 500, 348, 62, 60
# The sparkline is drawn on a log scale, so exploitability is clamped above zero.
SMALLEST_DRAWN_EXPLOITABILITY = 1e-4


def fetch_checkpoint(checkpoint_url: str) -> dict | None:
    try:
        with urllib.request.urlopen(checkpoint_url, timeout=REQUEST_TIMEOUT_SECONDS) as response:
            return json.load(response)
    except urllib.error.HTTPError as http_error:
        # The site repository may not have published a checkpoint yet. Any other failure should stop the run.
        if 404 == http_error.code:
            return None
        raise


def render_exploitability_sparkline(theme: Theme, exploitability_history: list[dict]) -> str:
    log_exploitabilities = [
        math.log10(max(measurement["exploitability"], SMALLEST_DRAWN_EXPLOITABILITY))
        for measurement in exploitability_history
    ]
    highest, lowest = max(log_exploitabilities), min(log_exploitabilities)
    drawn_range = (highest - lowest) or 1
    last_index = max(len(log_exploitabilities) - 1, 1)
    points = " ".join(
        f"{SPARKLINE_LEFT + SPARKLINE_WIDTH * index / last_index:.1f},"
        f"{SPARKLINE_TOP + SPARKLINE_HEIGHT * (highest - log_exploitability) / drawn_range:.1f}"
        for index, log_exploitability in enumerate(log_exploitabilities)
    )
    return f'<polyline points="{points}" fill="none" stroke="{theme.accent}" stroke-width="2" stroke-linejoin="round"/>'


def render_kuhn_card(theme: Theme, checkpoint: dict) -> str:
    exploitability_history = checkpoint["exploitabilityHistory"]
    headline_stats = (
        (f'{checkpoint["iterations"]:,}', "self-play iterations"),
        (f'{exploitability_history[-1]["exploitability"]:.4f}', "exploitability, chips per hand"),
    )
    stats = "".join(
        f'<text x="{32 + stat_index * 200}" y="96" font-family="{SANS_FONT}" font-size="28" font-weight="700" '
        f'fill="{theme.text}">{value}</text>'
        f'<text x="{32 + stat_index * 200}" y="116" font-family="{MONO_FONT}" font-size="11" '
        f'fill="{theme.muted}">{label}</text>'
        for stat_index, (value, label) in enumerate(headline_stats)
    )
    body = (
        f'<g font-family="{MONO_FONT}" font-size="11.5" fill="{theme.muted}" letter-spacing="1.2">'
        '<text x="32" y="40">KUHN POKER BOT / LEARNING BY SELF-PLAY</text>'
        f'<text x="848" y="40" text-anchor="end">PLAY IT</text></g>'
        f"{stats}{render_exploitability_sparkline(theme, exploitability_history)}"
        f'<text x="{SPARKLINE_LEFT}" y="{SPARKLINE_TOP + SPARKLINE_HEIGHT + 16}" font-family="{MONO_FONT}" '
        f'font-size="10" fill="{theme.muted}">exploitability, log scale. Zero is a Nash equilibrium.</text>'
    )
    return wrap_in_card(CARD_WIDTH, CARD_HEIGHT, theme, "Kuhn poker bot learning by self-play", body)


def main() -> None:
    checkpoint = fetch_checkpoint(os.environ.get("KUHN_CHECKPOINT_URL", DEFAULT_CHECKPOINT_URL))
    if None is checkpoint:
        print("No published checkpoint yet. The existing card is left unchanged.")
        return
    if 0 == len(checkpoint["exploitabilityHistory"]):
        raise SystemExit("The checkpoint has no exploitability measurements to draw")
    write_svg_for_each_theme("kuhn-bot", lambda theme: render_kuhn_card(theme, checkpoint))


if "__main__" == __name__:
    main()

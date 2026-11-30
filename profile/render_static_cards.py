import json
from html import escape
from pathlib import Path

from svg_theme import MONO_FONT, REPOSITORY_ROOT, SANS_FONT, Theme, wrap_in_card, write_svg_for_each_theme

PROFILE = json.loads((Path(__file__).resolve().parent / "profile.json").read_text(encoding="utf-8"))

HERO_WIDTH, HERO_HEIGHT = 880, 250
PROJECT_CARD_WIDTH, PROJECT_CARD_HEIGHT = 432, 186

MERKLE_LEAF_COUNT = 8
MERKLE_LEVEL_COUNT = 4
PROOF_CYCLE_SECONDS = 10
# Each pair is a leaf whose inclusion proof lights up, and the second it starts.
PROOF_SCHEDULE = ((2, 0.5), (5, 2.7), (0, 4.9), (7, 7.1))


def describe_ledger_head() -> str:
    ledger_head = json.loads((REPOSITORY_ROOT / "ledger" / "head.json").read_text(encoding="utf-8"))
    if 0 == ledger_head["leaf_count"]:
        return "Merkle inclusion proof"
    short_root = ledger_head["root"].removeprefix("sha256:")[:12]
    return f'ledger root {short_root} / {ledger_head["leaf_count"]} leaves'


def merkle_node_position(level: int, index: int) -> tuple[float, float]:
    leaves_under_node = 2**level
    first_leaf_x = 628 + index * leaves_under_node * 30
    return first_leaf_x + (leaves_under_node - 1) * 15, 208 - level * 42


def render_merkle_tree(theme: Theme) -> str:
    edges, nodes = [], []
    for level in range(MERKLE_LEVEL_COUNT):
        for index in range(MERKLE_LEAF_COUNT >> level):
            x, y = merkle_node_position(level, index)
            if level < MERKLE_LEVEL_COUNT - 1:
                parent_x, parent_y = merkle_node_position(level + 1, index // 2)
                edges.append(f'<line x1="{x}" y1="{y}" x2="{parent_x}" y2="{parent_y}"/>')
            nodes.append(f'<circle cx="{x}" cy="{y}" r="5"/>')
    return (
        f'<g stroke="{theme.border}" stroke-width="1.5">{"".join(edges)}</g>'
        f'<g fill="{theme.surface}" stroke="{theme.muted}" stroke-width="1.5">{"".join(nodes)}</g>'
    )


def render_opacity_pulse(start_second: float) -> str:
    key_times = [0, start_second, start_second + 0.3, start_second + 1.5, start_second + 1.9, PROOF_CYCLE_SECONDS]
    return (
        '<animate attributeName="opacity" values="0;0;1;1;0;0" '
        f'keyTimes="{";".join(f"{second / PROOF_CYCLE_SECONDS:.3f}" for second in key_times)}" '
        f'dur="{PROOF_CYCLE_SECONDS}s" repeatCount="indefinite"/>'
    )


def render_inclusion_proof(theme: Theme, leaf_index: int, start_second: float) -> str:
    highlighted_steps = []
    for level in range(MERKLE_LEVEL_COUNT):
        x, y = merkle_node_position(level, leaf_index >> level)
        pulse = render_opacity_pulse(start_second + level * 0.2)
        if 0 < level:
            child_x, child_y = merkle_node_position(level - 1, leaf_index >> (level - 1))
            highlighted_steps.append(
                f'<line x1="{child_x}" y1="{child_y}" x2="{x}" y2="{y}" stroke="{theme.accent}" '
                f'stroke-width="2" opacity="0">{pulse}</line>'
            )
        highlighted_steps.append(
            f'<circle cx="{x}" cy="{y}" r="5" fill="{theme.accent}" opacity="0">{pulse}</circle>'
        )
    return "".join(highlighted_steps)


def render_typed_focus_line(theme: Theme, line_index: int, focus_line: dict[str, str]) -> str:
    baseline_y = 172 + line_index * 22
    clip_id = f"typed-line-{line_index}"
    return (
        f'<clipPath id="{clip_id}"><rect x="32" y="{baseline_y - 14}" width="0" height="20">'
        f'<animate attributeName="width" from="0" to="570" dur="1.1s" '
        f'begin="{0.4 + line_index * 1.2}s" fill="freeze"/></rect></clipPath>'
        f'<text clip-path="url(#{clip_id})" x="32" y="{baseline_y}" font-family="{MONO_FONT}" '
        f'font-size="13" xml:space="preserve" fill="{theme.text}">'
        f'<tspan fill="{theme.accent}">{escape(focus_line["label"]):<9}</tspan>'
        f'{escape(focus_line["text"])}</text>'
    )


def render_hero(theme: Theme) -> str:
    focus_lines = "".join(
        render_typed_focus_line(theme, line_index, focus_line)
        for line_index, focus_line in enumerate(PROFILE["focus_lines"])
    )
    proofs = "".join(render_inclusion_proof(theme, leaf, start) for leaf, start in PROOF_SCHEDULE)
    body = (
        f'<g font-family="{MONO_FONT}" font-size="11.5" fill="{theme.muted}" letter-spacing="1.2">'
        '<text x="32" y="40">PROFILE / AI INFRASTRUCTURE</text>'
        f'<text x="848" y="40" text-anchor="end">{escape(PROFILE["location"]).upper()}</text></g>'
        f'<text x="32" y="102" font-family="{SANS_FONT}" font-size="38" font-weight="700" '
        f'fill="{theme.text}">{escape(PROFILE["name"])}</text>'
        f'<text x="32" y="132" font-family="{SANS_FONT}" font-size="16" '
        f'fill="{theme.muted}">{escape(PROFILE["tagline"])}</text>'
        f"{focus_lines}{render_merkle_tree(theme)}{proofs}"
        f'<text x="733" y="234" text-anchor="middle" font-family="{MONO_FONT}" font-size="10" '
        f'fill="{theme.muted}">{describe_ledger_head()}</text>'
    )
    return wrap_in_card(HERO_WIDTH, HERO_HEIGHT, theme, escape(f'{PROFILE["name"]}: {PROFILE["tagline"]}'), body)


def render_project_card(theme: Theme, project: dict) -> str:
    description = "".join(
        f'<text x="24" y="{96 + line_index * 20}">{escape(line)}</text>'
        for line_index, line in enumerate(project["description_lines"])
    )
    link_arrow = (
        ""
        if None is project["url"]
        else f'<path d="M394 160h14m-5-5l5 5-5 5" fill="none" stroke="{theme.accent}" '
        'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
    )
    body = (
        f'<g font-family="{MONO_FONT}" font-size="11" letter-spacing="1.1">'
        f'<text x="24" y="34" fill="{theme.accent}">{escape(project["category"]).upper()}</text>'
        f'<text x="408" y="34" text-anchor="end" fill="{theme.muted}">{escape(project["status"]).upper()}</text></g>'
        f'<text x="24" y="66" font-family="{SANS_FONT}" font-size="20" font-weight="700" '
        f'fill="{theme.text}">{escape(project["name"])}</text>'
        f'<g font-family="{SANS_FONT}" font-size="13.5" fill="{theme.muted}">{description}</g>'
        f'<text x="24" y="164" font-family="{MONO_FONT}" font-size="11.5" '
        f'fill="{theme.muted}">{escape(project["stack"])}</text>{link_arrow}'
    )
    return wrap_in_card(PROJECT_CARD_WIDTH, PROJECT_CARD_HEIGHT, theme, escape(project["name"]), body)


def render_sign_ledger_button(theme: Theme) -> str:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 220 44" width="220" height="44" role="img">'
        f'<title>Sign the ledger</title><rect width="220" height="44" rx="8" fill="{theme.accent}"/>'
        f'<text x="98" y="27" text-anchor="middle" font-family="{SANS_FONT}" font-size="14" font-weight="700" '
        f'fill="{theme.surface}">Sign the ledger</text>'
        f'<path d="M168 22h14m-5-5l5 5-5 5" fill="none" stroke="{theme.surface}" stroke-width="1.8" '
        'stroke-linecap="round" stroke-linejoin="round"/></svg>\n'
    )


def main() -> None:
    write_svg_for_each_theme("hero", render_hero)
    write_svg_for_each_theme("button-sign-ledger", render_sign_ledger_button)
    for project in PROFILE["projects"]:
        write_svg_for_each_theme(f'project-{project["slug"]}', lambda theme: render_project_card(theme, project))


if "__main__" == __name__:
    main()

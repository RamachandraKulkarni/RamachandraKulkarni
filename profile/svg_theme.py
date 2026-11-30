from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIRECTORY = REPOSITORY_ROOT / "assets"

# SVGs embedded as images cannot load web fonts, so only system stacks are used.
SANS_FONT = "-apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO_FONT = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"


@dataclass(frozen=True)
class Theme:
    name: str
    surface: str
    border: str
    text: str
    muted: str
    accent: str
    signal: str


THEMES = (
    Theme("dark", "#0f1620", "#263041", "#e6edf3", "#8b98a9", "#3ddc97", "#f5a524"),
    Theme("light", "#f7f9fb", "#d5dce5", "#111823", "#5a6676", "#0a8f5b", "#b86e00"),
)


def wrap_in_card(width: int, height: int, theme: Theme, accessible_title: str, body: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img">'
        f"<title>{accessible_title}</title>"
        f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="10" '
        f'fill="{theme.surface}" stroke="{theme.border}"/>'
        f"{body}</svg>\n"
    )


def write_svg_for_each_theme(file_stem: str, render_for_theme: Callable[[Theme], str]) -> None:
    ASSETS_DIRECTORY.mkdir(exist_ok=True)
    for theme in THEMES:
        (ASSETS_DIRECTORY / f"{file_stem}-{theme.name}.svg").write_text(
            render_for_theme(theme), encoding="utf-8"
        )

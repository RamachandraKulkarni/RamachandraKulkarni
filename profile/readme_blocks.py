import re

from svg_theme import REPOSITORY_ROOT

README_PATH = REPOSITORY_ROOT / "README.md"


def replace_readme_block(block_name: str, block_content: str) -> None:
    block = re.compile(rf"(<!-- {block_name}:start -->\n).*?(<!-- {block_name}:end -->)", re.DOTALL)
    readme = README_PATH.read_text(encoding="utf-8")
    updated_readme, replacement_count = block.subn(lambda match: match[1] + block_content + match[2], readme)
    if 1 != replacement_count:
        raise SystemExit(f"README.md must contain exactly one {block_name}:start / {block_name}:end block")
    README_PATH.write_text(updated_readme, encoding="utf-8")


def render_themed_picture(asset_stem: str, width: str, alt_text: str) -> str:
    return (
        f'<picture><source media="(prefers-color-scheme: dark)" srcset="assets/{asset_stem}-dark.svg">'
        f'<img src="assets/{asset_stem}-light.svg" width="{width}" alt="{alt_text}"></picture>'
    )

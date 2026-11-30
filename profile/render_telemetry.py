import json
import os
import urllib.request
from collections import Counter
from datetime import date
from html import escape
from itertools import takewhile

from readme_blocks import replace_readme_block
from render_static_cards import PROFILE
from svg_theme import MONO_FONT, SANS_FONT, Theme, wrap_in_card, write_svg_for_each_theme

GITHUB_GRAPHQL_URL = "https://api.github.com/graphql"
DISPLAYED_RECENT_REPOSITORY_COUNT = 3
REQUEST_TIMEOUT_SECONDS = 30
TELEMETRY_WIDTH, TELEMETRY_HEIGHT = 880, 210
DISPLAYED_LANGUAGE_COUNT = 4
WEEK_BAR_MAX_HEIGHT = 50
FALLBACK_LANGUAGE_COLOR = "#8b98a9"

TELEMETRY_QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar { totalContributions weeks { contributionDays { contributionCount } } }
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      nodes { languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name color } } } }
    }
    recentlyPushed: repositories(
      first: 6, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, orderBy: {field: PUSHED_AT, direction: DESC}
    ) { nodes { name url } }
  }
}
"""


def require_environment_variable(name: str) -> str:
    value = os.environ.get(name, "")
    if "" == value:
        raise SystemExit(f"{name} is required to fetch telemetry")
    return value


def fetch_github_user(login: str, token: str) -> dict:
    request = urllib.request.Request(
        GITHUB_GRAPHQL_URL,
        data=json.dumps({"query": TELEMETRY_QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
        payload = json.load(response)
    # GraphQL reports failures in a 200 response, so they must be checked explicitly.
    if "errors" in payload or None is payload.get("data", {}).get("user"):
        raise SystemExit(f"GitHub returned no user for {login}: {payload.get('errors')}")
    return payload["data"]["user"]


def count_current_streak_days(daily_contribution_counts: list[int]) -> int:
    # Today is still in progress, so an empty today does not break the streak.
    completed_days = daily_contribution_counts[:-1] if 0 == daily_contribution_counts[-1] else daily_contribution_counts
    return sum(1 for _ in takewhile(lambda count: 0 < count, reversed(completed_days)))


def summarize_contributions(contribution_calendar: dict) -> dict:
    weekly_day_counts = [
        [day["contributionCount"] for day in week["contributionDays"]] for week in contribution_calendar["weeks"]
    ]
    daily_contribution_counts = [count for week in weekly_day_counts for count in week]
    if 0 == len(daily_contribution_counts):
        raise SystemExit("GitHub returned an empty contribution calendar")
    return {
        "total": contribution_calendar["totalContributions"],
        "active_days": sum(1 for count in daily_contribution_counts if 0 < count),
        "current_streak_days": count_current_streak_days(daily_contribution_counts),
        "weekly_totals": [sum(week) for week in weekly_day_counts],
    }


def rank_language_shares(repositories: list[dict], excluded_languages: list[str]) -> list[dict]:
    bytes_by_language: Counter[str] = Counter()
    color_by_language: dict[str, str] = {}
    for repository in repositories:
        for language_edge in repository["languages"]["edges"]:
            language_name = language_edge["node"]["name"]
            if language_name in excluded_languages:
                continue
            bytes_by_language[language_name] += language_edge["size"]
            color_by_language[language_name] = language_edge["node"]["color"] or FALLBACK_LANGUAGE_COLOR
    displayed_languages = bytes_by_language.most_common(DISPLAYED_LANGUAGE_COUNT)
    displayed_bytes = sum(size for _, size in displayed_languages)
    return [
        {"name": name, "color": color_by_language[name], "share": size / displayed_bytes}
        for name, size in displayed_languages
    ]


def render_recent_work_line(recently_pushed_repositories: list[dict], profile_login: str) -> str:
    # The profile repository is pushed by its own workflows, so it would always rank first.
    project_repositories = [
        repository for repository in recently_pushed_repositories if profile_login != repository["name"]
    ]
    repository_links = ", ".join(
        f'[{repository["name"]}]({repository["url"]})'
        for repository in project_repositories[:DISPLAYED_RECENT_REPOSITORY_COUNT]
    )
    return f"Recently pushed: {repository_links}\n"


def render_headline_stats(theme: Theme, contributions: dict) -> str:
    headline_stats = (
        (f'{contributions["total"]:,}', "contributions"),
        (str(contributions["active_days"]), "active days"),
        (str(contributions["current_streak_days"]), "day streak"),
    )
    return "".join(
        f'<text x="{32 + stat_index * 140}" y="90" font-family="{SANS_FONT}" font-size="28" '
        f'font-weight="700" fill="{theme.text}">{value}</text>'
        f'<text x="{32 + stat_index * 140}" y="110" font-family="{MONO_FONT}" font-size="11" '
        f'fill="{theme.muted}">{label}</text>'
        for stat_index, (value, label) in enumerate(headline_stats)
    )


def render_language_shares(theme: Theme, language_shares: list[dict]) -> str:
    bar_left, bar_width = 470, 378
    segments, legend_entries = [], []
    segment_left = float(bar_left)
    for language_index, language in enumerate(language_shares):
        segment_width = bar_width * language["share"]
        segments.append(
            f'<rect x="{segment_left:.1f}" y="68" width="{segment_width:.1f}" height="8" fill="{language["color"]}"/>'
        )
        segment_left += segment_width
        legend_x = bar_left + (language_index % 2) * 189
        legend_y = 98 + (language_index // 2) * 18
        legend_entries.append(
            f'<circle cx="{legend_x + 4}" cy="{legend_y - 4}" r="4" fill="{language["color"]}"/>'
            f'<text x="{legend_x + 14}" y="{legend_y}">{escape(language["name"])} {language["share"]:.0%}</text>'
        )
    return (
        f'<clipPath id="language-bar"><rect x="{bar_left}" y="68" width="{bar_width}" height="8" rx="4"/></clipPath>'
        f'<g clip-path="url(#language-bar)">{"".join(segments)}</g>'
        f'<g font-family="{MONO_FONT}" font-size="11" fill="{theme.muted}">{"".join(legend_entries)}</g>'
    )


def render_weekly_bars(theme: Theme, weekly_totals: list[int]) -> str:
    chart_left, chart_width, baseline_y, bar_gap = 32, 816, 186, 4
    bar_width = (chart_width - bar_gap * (len(weekly_totals) - 1)) / len(weekly_totals)
    busiest_week_total = max(max(weekly_totals), 1)
    bars = []
    for week_index, week_total in enumerate(weekly_totals):
        bar_height = max(2, WEEK_BAR_MAX_HEIGHT * week_total / busiest_week_total)
        bars.append(
            f'<rect x="{chart_left + week_index * (bar_width + bar_gap):.1f}" y="{baseline_y - bar_height:.1f}" '
            f'width="{bar_width:.1f}" height="{bar_height:.1f}" rx="1.5" '
            f'fill="{theme.border if 0 == week_total else theme.accent}"/>'
        )
    return "".join(bars)


def render_telemetry(theme: Theme, contributions: dict, language_shares: list[dict], refreshed_on: date) -> str:
    body = (
        f'<g font-family="{MONO_FONT}" font-size="11.5" fill="{theme.muted}" letter-spacing="1.2">'
        '<text x="32" y="40">TELEMETRY / LAST 12 MONTHS</text>'
        f'<text x="848" y="40" text-anchor="end">UPDATED {refreshed_on.isoformat()}</text></g>'
        f"{render_headline_stats(theme, contributions)}"
        f"{render_language_shares(theme, language_shares)}"
        f'{render_weekly_bars(theme, contributions["weekly_totals"])}'
    )
    return wrap_in_card(TELEMETRY_WIDTH, TELEMETRY_HEIGHT, theme, "GitHub activity over the last 12 months", body)


def main() -> None:
    profile_login = require_environment_variable("PROFILE_LOGIN")
    github_user = fetch_github_user(profile_login, require_environment_variable("GITHUB_TOKEN"))
    replace_readme_block("now", render_recent_work_line(github_user["recentlyPushed"]["nodes"], profile_login))
    contributions = summarize_contributions(github_user["contributionsCollection"]["contributionCalendar"])
    language_shares = rank_language_shares(github_user["repositories"]["nodes"], PROFILE["excluded_languages"])
    write_svg_for_each_theme(
        "telemetry", lambda theme: render_telemetry(theme, contributions, language_shares, date.today())
    )


if "__main__" == __name__:
    main()

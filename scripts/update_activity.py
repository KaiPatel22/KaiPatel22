#!/usr/bin/env python3
"""Fetch GitHub contribution aggregates and render self-hosted terminal SVGs."""
import argparse
import datetime as dt
import json
from pathlib import Path
import subprocess
from html import escape

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets'
USER = 'KaiPatel22'
COLORS = {'bg': '#11131c', 'bar': '#1c1f2e', 'edge': '#303349', 'text': '#c9d1d9', 'muted': '#9297b0', 'purple': '#a78bfa', 'green': '#7ee787', 'blue': '#58a6ff', 'amber': '#fcd34d'}
QUERY = '''query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      totalCommitContributions totalPullRequestContributions
      contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } }
    }
  }
}'''


def text(x, y, value, color='text', size=16, extra=''):
    return f'<text x="{x}" y="{y}" fill="{COLORS[color]}" font-size="{size}" {extra}>{escape(str(value))}</text>'


def window(width, height, title, description):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">', f'<title id="title">{escape(title)}</title><desc id="desc">{escape(description)}</desc>', '<style>text{font-family:ui-monospace,SFMono-Regular,Consolas,monospace}.cursor{animation:blink 1.1s steps(1) infinite}@keyframes blink{50%{opacity:0}}@media(prefers-reduced-motion:reduce){.cursor{animation:none}}</style>', f'<rect x="1" y="1" width="{width-2}" height="{height-2}" rx="12" fill="{COLORS["bg"]}" stroke="{COLORS["edge"]}"/>', f'<path d="M13 1H{width-13}Q{width-1} 1 {width-1} 13V42H1V13Q1 1 13 1" fill="{COLORS["bar"]}"/>', '<circle cx="22" cy="22" r="5" fill="#ff5f56"/><circle cx="40" cy="22" r="5" fill="#ffbd2e"/><circle cx="58" cy="22" r="5" fill="#27c93f"/>', text(width/2+25, 27, title, 'muted', 12, 'text-anchor="middle"')]


def prompt(y, command, size=17):
    return text(24, y, 'kai@github', 'purple', size) + text(137, y, '~ $', 'green', size) + text(184, y, command, size=size)


def intro(mobile=False):
    width, height = (480, 452) if mobile else (960, 352)
    parts = window(width, height, '~/KaiPatel22 — zsh', 'Kai Patel. Computer Science (MEng) @ University of Southampton. Previously Morgan Stanley and Infosys. Security tooling, distributed systems, homelabbing, and AI.')
    parts += [prompt(78, 'whoami --verbose'), text(24, 107, 'Kai Patel', size=23), text(24, 132, 'Computer Science (MEng) @ University of Southampton', size=14 if mobile else 16)]
    if mobile:
        parts += [text(24, 158, 'Previously: Morgan Stanley / Infosys', 'muted'), prompt(201, 'cat interests.txt'), text(24, 230, 'Security tooling · distributed systems'), text(24, 255, 'Homelabbing · AI'), prompt(297, 'ls toolbox/'), text(24, 327, 'Python  Java  Spring Boot', 'blue'), text(24, 352, 'JavaScript  HTML  Bash  Git', 'blue'), text(24, 377, 'LaTeX  Docker  Jira', 'blue'), prompt(418, '')]
        cursor_y = 404
    else:
        parts += [text(24, 158, 'Previously: Morgan Stanley / Infosys', 'muted'), prompt(201, 'cat interests.txt'), text(24, 229, 'Security tooling · distributed systems · homelabbing · AI'), prompt(270, 'ls toolbox/'), text(24, 298, 'Python  Java  Spring Boot  JavaScript  HTML  Bash  Git  LaTeX  Docker  Jira', 'blue'), prompt(330, '')]
        cursor_y = 316
    parts += [f'<rect class="cursor" x="184" y="{cursor_y}" width="10" height="18" fill="{COLORS["text"]}"/>', '</svg>']
    return '\n'.join(parts) + '\n'


def fetch():
    today = dt.datetime.now(dt.timezone.utc).date()
    start = today - dt.timedelta(days=90)
    end = today - dt.timedelta(days=1)
    result = subprocess.run(['gh', 'api', 'graphql', '-f', f'query={QUERY}', '-f', f'login={USER}', '-f', f'from={start}T00:00:00Z', '-f', f'to={end}T23:59:59Z'], check=True, capture_output=True, text=True)
    payload = json.loads(result.stdout)
    if payload.get('errors'):
        raise RuntimeError(json.dumps(payload['errors']))
    collection = payload['data']['user']['contributionsCollection']
    days = sorted((day for week in collection['contributionCalendar']['weeks'] for day in week['contributionDays'] if str(start) <= day['date'] <= str(end)), key=lambda day: day['date'])
    if len(days) != 90 or len({day['date'] for day in days}) != 90:
        raise ValueError('Expected 90 unique complete UTC days; refusing to replace the dashboard.')
    return {'username': USER, 'start': str(start), 'end': str(end), 'updated_at': dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'), 'commits': collection['totalCommitContributions'], 'pull_requests': collection['totalPullRequestContributions'], 'days': days}


def dashboard(data, mobile=False):
    width, height = (480, 640) if mobile else (960, 470)
    days = data['days']
    counts = [day['contributionCount'] for day in days]
    total, active = sum(counts), sum(count > 0 for count in counts)
    metrics = [('CONTRIBUTIONS', total, 'GitHub calendar', 'green'), ('COMMITS', data['commits'], 'Commit contributions', 'purple'), ('PULL REQUESTS', data['pull_requests'], 'Opened in this window', 'amber'), ('ACTIVE DAYS', f'{active}/90', 'Days with contributions', 'blue')]
    parts = window(width, height, '~/KaiPatel22 — activity', f'GitHub activity from {data["start"]} to {data["end"]}: {total} contributions, {data["commits"]} commit contributions, {data["pull_requests"]} pull requests opened, {active} active days.')
    parts += [prompt(79, 'gh activity --days 90'), text(24, 105, 'Last 90 complete days · UTC', 'muted', 13)]
    for i, (label, value, detail, color) in enumerate(metrics):
        x = 24 + (i % 2 if mobile else i) * (224 if mobile else 232)
        y = 126 + (i // 2 * 120 if mobile else 0)
        parts += [f'<rect x="{x}" y="{y}" width="{208 if mobile else 216}" height="104" rx="7" fill="#171a26" stroke="{COLORS["edge"]}"/>', text(x+14, y+24, label, 'muted', 12), text(x+14, y+61, f'{value:,}' if isinstance(value, int) else value, color, 30), text(x+14, y+86, detail, 'muted', 11)]
    top = 417 if mobile else 291
    left, right, bottom = 42, width-28, top+87
    parts += [text(24, top-23, 'DAILY CONTRIBUTIONS', 'green', 13)]
    peak = max(max(counts), 1)
    for value in sorted({0, (peak+1)//2, peak}):
        y = bottom - value/peak*87
        parts += [f'<line x1="{left}" y1="{y:.1f}" x2="{right}" y2="{y:.1f}" stroke="{COLORS["edge"]}" stroke-dasharray="3 5"/>', text(left-9, round(y+4, 1), value, 'muted', 10, 'text-anchor="end"')]
    points = [(left+i*(right-left)/(len(counts)-1), bottom-count/peak*87) for i,count in enumerate(counts)]
    line = ' '.join(f'{x:.1f},{y:.1f}' for x,y in points)
    parts += [f'<polygon points="{left},{bottom} {line} {right},{bottom}" fill="{COLORS["purple"]}" opacity="0.12"/>', f'<polyline points="{line}" fill="none" stroke="{COLORS["purple"]}" stroke-width="2" stroke-linejoin="round"/>', text(left, bottom+22, data['start'], 'muted', 11), text(right, bottom+22, data['end'], 'muted', 11, 'text-anchor="end"')]
    footer_y = height-39
    parts += [f'<line x1="24" y1="{footer_y-16}" x2="{width-24}" y2="{footer_y-16}" stroke="{COLORS["edge"]}"/>', text(24, footer_y+2, 'source: GitHub GraphQL · daily snapshot', 'muted', 11), text(24, footer_y+20, 'updated: '+data['updated_at'][:10]+' UTC', 'muted', 11), '</svg>']
    return '\n'.join(parts) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--from-file', type=Path, help='Render an existing snapshot without network access')
    args = parser.parse_args()
    data = json.loads(args.from_file.read_text()) if args.from_file else fetch()
    ASSETS.mkdir(exist_ok=True)
    for mobile in (False, True):
        suffix = '-mobile' if mobile else ''
        (ASSETS / f'terminal-intro{suffix}.svg').write_text(intro(mobile))
        (ASSETS / f'github-activity{suffix}.svg').write_text(dashboard(data, mobile))
    (ASSETS / 'github-activity.json').write_text(json.dumps(data, indent=2)+'\n')
    print(f'Rendered terminal assets for {data["start"]} through {data["end"]}.')


if __name__ == '__main__':
    main()

"""
KayaSparsha — Live Multi-Agent Dashboard
A beautiful auto-refreshing terminal dashboard using the Rich library.

Run:
  python dashboard.py           Watch dashboard live (auto-refresh every 3s)
  python dashboard.py --once    Print snapshot and exit

Shows:
  ┌─────────────────────────────────────────────────────────────┐
  │  🌿 KayaSparsha Marketing Orchestrator — Live Dashboard     │
  ├──────────────────┬──────────────────────────────────────────┤
  │  AGENT STATUS    │  RECENT PIPELINE RUNS                    │
  │  Research Agent  │  Run #4  done  2025-07-01 08:00          │
  │  Content Agent   │  Run #3  done  2025-06-30 19:30          │
  │  Media Agent     │  ...                                     │
  │  Publisher Agent │                                          │
  ├──────────────────┴──────────────────────────────────────────┤
  │  RECENT PUBLISHED POSTS                                     │
  ├─────────────────────────────────────────────────────────────┤
  │  LIVE AGENT LOG                                             │
  └─────────────────────────────────────────────────────────────┘
"""

import argparse
import sys
import time
from datetime import datetime

try:
    from rich.console import Console
    from rich.layout  import Layout
    from rich.live    import Live
    from rich.panel   import Panel
    from rich.table   import Table
    from rich.text    import Text
    from rich.columns import Columns
    from rich         import box
    HAS_RICH = True
except ImportError:
    HAS_RICH = False

import pipeline_db as db

# Import agents from the orchestrator so we get live status
try:
    from orchestrator import ALL_AGENTS
    AGENTS_AVAILABLE = True
except Exception:
    ALL_AGENTS = []
    AGENTS_AVAILABLE = False


console = Console()


# ── Status colours ────────────────────────────────────────────────────────────

STATUS_STYLE = {
    'idle':    ('dim',    '⏸ '),
    'running': ('yellow', '▶ '),
    'success': ('green',  '✓ '),
    'error':   ('red',    '✗ '),
    'done':    ('green',  '✓ '),
    'running_pipeline': ('yellow', '▶ '),
}

LEVEL_STYLE = {
    'info':  'dim white',
    'warn':  'yellow',
    'error': 'bold red',
}


# ── Renderable builders ───────────────────────────────────────────────────────

def _agent_table() -> Table:
    """Build the Agent Status table."""
    t = Table(
        title       = '🤖 Agent Status',
        box         = box.SIMPLE_HEAD,
        show_header = True,
        header_style= 'bold cyan',
        expand      = True,
    )
    t.add_column('Agent',       style='bold', min_width=18)
    t.add_column('Status',      min_width=10)
    t.add_column('Current Task', min_width=30)
    t.add_column('Last Run',    min_width=10)
    t.add_column('Runs',        justify='right', min_width=4)

    if not ALL_AGENTS:
        t.add_row('[dim]No agents loaded[/dim]', '', '', '', '')
        return t

    for agent in ALL_AGENTS:
        r      = agent.report()
        style, icon = STATUS_STYLE.get(r['status'], ('white', '• '))
        status_text = Text(f'{icon}{r["status"]}', style=style)
        task   = (r['task'] or '—')[:45]
        t.add_row(
            r['name'],
            status_text,
            task,
            r['last_run'],
            str(r['run_count']),
        )

    return t


def _pipeline_table() -> Table:
    """Build the Recent Pipeline Runs table."""
    t = Table(
        title       = '📋 Pipeline Runs',
        box         = box.SIMPLE_HEAD,
        show_header = True,
        header_style= 'bold cyan',
        expand      = True,
    )
    t.add_column('Run',     min_width=4,  justify='right')
    t.add_column('Status',  min_width=10)
    t.add_column('Trigger', min_width=20)
    t.add_column('Started', min_width=16)
    t.add_column('Topic',   min_width=25)

    runs = db.get_recent_runs(limit=8)
    if not runs:
        t.add_row('[dim]No runs yet[/dim]', '', '', '', '')
        return t

    for run in runs:
        style, icon = STATUS_STYLE.get(run.get('status', ''), ('white', '• '))
        status_text = Text(f'{icon}{run["status"]}', style=style)
        started = (run.get('started_at') or '')[:16]
        topic   = (run.get('topic_hint') or '(auto)')[:30]
        t.add_row(
            f'#{run["id"]}',
            status_text,
            run.get('trigger', ''),
            started,
            topic,
        )

    return t


def _posts_table() -> Table:
    """Build the Recent Published Posts table."""
    t = Table(
        title       = '📱 Recent Posts',
        box         = box.SIMPLE_HEAD,
        show_header = True,
        header_style= 'bold cyan',
        expand      = True,
    )
    t.add_column('Time',      min_width=16)
    t.add_column('Platform',  min_width=18)
    t.add_column('Post ID',   min_width=18)
    t.add_column('Caption preview', min_width=45)

    posts = db.get_recent_posts(limit=12)
    if not posts:
        t.add_row('[dim]No posts yet[/dim]', '', '', '')
        return t

    platform_style = {
        'instagram':       'magenta',
        'instagram_story': 'bright_magenta',
        'facebook':        'blue',
        'whatsapp':        'green',
    }

    for p in posts:
        ts       = (p.get('published_at') or '')[:16]
        platform = p.get('platform', '')
        p_style  = platform_style.get(platform, 'white')
        cap_prev = (p.get('caption') or '')[:50].replace('\n', ' ')
        t.add_row(
            ts,
            Text(f'● {platform}', style=p_style),
            p.get('post_id', '') or '[dim]N/A[/dim]',
            f'[dim]{cap_prev}[/dim]',
        )

    return t


def _log_panel(lines: int = 20) -> Panel:
    """Build the Live Agent Log panel."""
    logs = db.get_recent_logs(limit=lines)
    logs = list(reversed(logs))  # oldest first

    text = Text()
    for entry in logs:
        ts      = (entry.get('created_at') or '')[-8:]   # HH:MM:SS
        agent   = (entry.get('agent') or '').upper()[:12]
        level   = entry.get('level', 'info')
        message = entry.get('message', '')

        l_style = LEVEL_STYLE.get(level, 'white')
        text.append(f'[{ts}] ', style='dim')
        text.append(f'{agent:<12} ', style='bold cyan')
        text.append(f'{message}\n', style=l_style)

    return Panel(text, title='📡 Live Agent Log', border_style='dim', padding=(0, 1))


def _header() -> Panel:
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    runs = db.get_recent_runs(limit=1)
    current_run = f'Run #{runs[0]["id"]} — {runs[0]["status"]}' if runs else 'No runs yet'

    header_text = (
        f'[bold green]🌿 KayaSparsha Marketing Orchestrator[/bold green]  '
        f'[dim]|[/dim]  [cyan]{now}[/cyan]  '
        f'[dim]|[/dim]  {current_run}'
    )
    return Panel(header_text, style='on #0a1a0a', padding=(0, 1))


# ── Full layout ───────────────────────────────────────────────────────────────

def _build_layout() -> Layout:
    layout = Layout()
    layout.split_column(
        Layout(name='header', size=3),
        Layout(name='top_row', size=12),
        Layout(name='posts',   size=16),
        Layout(name='log',     minimum_size=12),
    )
    layout['top_row'].split_row(
        Layout(name='agents',   ratio=1),
        Layout(name='pipeline', ratio=1),
    )
    return layout


def _update_layout(layout: Layout):
    layout['header'].update(_header())
    layout['agents'].update(_agent_table())
    layout['pipeline'].update(_pipeline_table())
    layout['posts'].update(_posts_table())
    layout['log'].update(_log_panel(lines=18))


# ── Plain-text fallback (no Rich) ─────────────────────────────────────────────

def _print_plain():
    print('\n=== KayaSparsha Orchestrator Dashboard ===')
    print(f'Time: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}\n')

    print('AGENTS:')
    for agent in ALL_AGENTS:
        r = agent.report()
        print(f'  {r["name"]:<20} {r["status"]:<10} {r["task"][:40]}')

    print('\nRECENT RUNS:')
    for run in db.get_recent_runs(limit=5):
        print(f'  #{run["id"]} {run["status"]:<8} {(run.get("started_at") or "")[:16]}  {run.get("trigger","")}')

    print('\nRECENT POSTS:')
    for p in db.get_recent_posts(limit=8):
        print(f'  {(p.get("published_at") or "")[:16]}  {p.get("platform",""):<20}  {(p.get("caption") or "")[:40]}')

    print('\nRECENT LOGS:')
    for entry in reversed(db.get_recent_logs(limit=15)):
        ts    = (entry.get('created_at') or '')[-8:]
        agent = (entry.get('agent') or '').upper()[:12]
        print(f'  [{ts}] {agent:<12} {entry.get("message","")[:70]}')
    print()


# ── Entry point ───────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description='KayaSparsha live dashboard')
    parser.add_argument('--once',     action='store_true', help='Print once and exit')
    parser.add_argument('--refresh',  type=float, default=3.0, help='Refresh interval in seconds')
    parser.add_argument('--plain',    action='store_true', help='Plain text output (no Rich)')
    args = parser.parse_args()

    if args.plain or not HAS_RICH:
        _print_plain()
        return

    if args.once:
        layout = _build_layout()
        _update_layout(layout)
        console.print(layout)
        return

    # Live auto-refreshing dashboard
    layout = _build_layout()
    try:
        with Live(layout, console=console, refresh_per_second=1, screen=True) as live:
            while True:
                _update_layout(layout)
                live.refresh()
                time.sleep(args.refresh)
    except KeyboardInterrupt:
        console.print('\n[green]Dashboard closed.[/green]')


if __name__ == '__main__':
    main()

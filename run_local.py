"""Interactive local launcher. The optional hidden prompt never writes the key."""
import getpass
import os
import subprocess
import sys
from pathlib import Path
from datetime import date


def launch():
    os.chdir(Path(__file__).resolve().parent)
    submit = date.fromisoformat(input('Submission date in IST [2027-01-01]: ').strip() or '2027-01-01')
    env = Path('.env')
    configured = env.exists() and any(
        line.startswith('GEMINI_API_KEY=') and line.partition('=')[2].strip()
        for line in env.read_text(encoding='utf-8-sig').splitlines())
    if not configured and not os.environ.get('GEMINI_API_KEY'):
        key = getpass.getpass('Gemini API key (hidden, session only): ').strip()
        if not key:
            raise SystemExit('No key supplied.')
        os.environ['GEMINI_API_KEY'] = key
    subprocess.run([sys.executable, 'main.py', 'final', '--submit', str(submit)], check=True)
    folder = Path('runs')/str(submit)/'final'
    subprocess.run([sys.executable, 'report.py', str(folder)], check=True)
    print('Results:', folder.resolve())


if __name__ == '__main__':
    try:
        launch()
    finally:
        if sys.platform == 'win32':
            input('Press Enter to close.')

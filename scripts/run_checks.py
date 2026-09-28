"""Run the documented audit checks and save UTF-8 logs plus machine-readable results.

Uses isolated databases for tests/browser fixtures. Run from any directory:
    .venv\\Scripts\\python.exe scripts/run_checks.py
"""
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / '.artifacts' / 'audit'
OUTPUT.mkdir(parents=True, exist_ok=True)
checks = [
    ('django-check', ['manage.py', 'check']),
    ('migration-check', ['manage.py', 'makemigrations', '--check', '--dry-run']),
    ('dependency-check', ['-m', 'pip', 'check']),
    ('source-template-check', ['scripts/verify_source.py']),
    ('backend-tests', ['manage.py', 'test', 'parking', '--noinput', '--verbosity', '2']),
    ('booking-browser-tests', ['scripts/verify_booking_ui.py']),
    ('full-browser-tests', ['scripts/verify_ui.py']),
]
results = []
for name, args in checks:
    # Each command writes its own evidence even when another check fails.
    started = datetime.now(timezone.utc)
    print('RUN ' + name, flush=True)
    try:
        completed = subprocess.run([sys.executable, *args], cwd=ROOT,
                                   capture_output=True, timeout=300)
        code = completed.returncode
        output = (completed.stdout + completed.stderr).decode('utf-8', errors='replace')
    except subprocess.TimeoutExpired:
        code, output = 124, 'Check exceeded the 300-second limit.'
    finished = datetime.now(timezone.utc)
    (OUTPUT / (name + '.txt')).write_text(output, encoding='utf-8')
    results.append({'name': name, 'command': [sys.executable, *args],
                    'exit_code': code, 'started_utc': started.isoformat(),
                    'duration_seconds': round((finished-started).total_seconds(), 3),
                    'log': '.artifacts/audit/' + name + '.txt'})
    (OUTPUT / 'check-results.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
    print(('PASS ' if code == 0 else 'FAIL ') + name, flush=True)
sys.exit(0 if all(item['exit_code'] == 0 for item in results) else 1)

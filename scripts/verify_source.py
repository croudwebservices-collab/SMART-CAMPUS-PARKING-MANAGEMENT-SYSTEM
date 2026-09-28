"""Compile first-party Python and Django templates without changing the database."""
import ast
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'parking_project.settings')
import django
django.setup()
from django.template.loader import get_template

python_files = [ROOT / 'manage.py']
for folder in ['parking', 'parking_project', 'scripts']:
    python_files.extend((ROOT / folder).rglob('*.py'))
for path in python_files:
    # AST parsing validates syntax without executing management/browser scripts.
    ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
templates = list((ROOT / 'templates').rglob('*.html')) + list((ROOT / 'templates').rglob('*.txt'))
for path in templates:
    get_template(path.relative_to(ROOT / 'templates').as_posix())
print(f'PASS: {len(python_files)} Python files and {len(templates)} Django templates compile.')

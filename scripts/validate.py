"""Validate the local build and repository links without accessing external services."""
import re
import subprocess
from pathlib import Path
from urllib.parse import unquote, urlsplit

root = Path(__file__).resolve().parents[1]
errors = []
for source in subprocess.check_output(['git', 'ls-files', '-z'], cwd=root).decode().split('\0'):
    if not source:
        continue
    path = root / source
    if path.suffix in {'.pem', '.key', '.db', '.env', '.sqlite', '.bak'} or path.name.startswith('.env'):
        errors.append(f'Unexpected configuration or local data file: {source}')
    if path.suffix != '.md':
        continue
    for dest in re.findall(r'\]\(([^)]+)\)', path.read_text(encoding='utf-8')):
        link = urlsplit(dest)
        if link.scheme or not link.path:
            continue
        target = (path.parent / unquote(link.path)).resolve()
        if not target.is_relative_to(root) or not target.exists():
            errors.append(f'{source}: invalid relative link {dest}')

for file in ['index.html', 'lab.html', 'api/index.py', 'requirements.txt', 'vercel.json']:
    if not (root / 'vercel' / file).is_file():
        errors.append(f'Build output missing: {file}')
if not errors:
    html = (root / 'vercel/index.html').read_text(encoding='utf-8')
    for token in ['__FAVICON__', '__WORKSPACE_LOGO__', 'LAB_DEMO_BASE64', '/* WORKSPACE */']:
        if token in html:
            errors.append(f'Unresolved build marker: {token}')
    for script in re.findall(r'<script>(.*?)</script>', html, re.S):
        subprocess.run(['node', '--check'], input=script, text=True, check=True)
if errors:
    raise SystemExit('\n'.join(errors))
print('Build, scripts and local documentation links verified.')

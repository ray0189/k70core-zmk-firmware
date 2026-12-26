from pathlib import Path
from hashlib import sha256
root = Path(__file__).resolve().parent
lines = (root / 'SHA256SUMS.txt').read_text().splitlines()
for entry in lines:
    digest, name = entry.split('  ', 1)
    path = root / name
    if not path.is_file() or sha256(path.read_bytes()).hexdigest() != digest:
        raise SystemExit('Missing or changed file: ' + name)
print('Verified', len(lines), 'files')

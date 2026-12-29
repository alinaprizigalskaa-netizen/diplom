import secrets
import sys
from pathlib import Path

major = sys.argv[1] if len(sys.argv) == 2 else '19'
if major not in ('17', '19'):
    raise SystemExit('select 17 or 19')
with Path('.env').open('x', encoding='utf-8') as out:
    print(f'PG_MAJOR={major}', file=out)
    for key in ('LAB_ADMIN', 'LAB_READER'):
        print(key, secrets.token_hex(24), sep='=', file=out)

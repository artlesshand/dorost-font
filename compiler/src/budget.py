"""Enforce the decimal 20 MB limit on each final standalone font."""
from pathlib import Path

LIMIT = 20_000_000

def check(path):
    size = Path(path).stat().st_size
    if size > LIMIT:
        raise ValueError(f'{path} is {size:,} bytes, exceeding {LIMIT:,}')
    print(f'{path} uses {size:,} bytes ({LIMIT-size:,} free)')

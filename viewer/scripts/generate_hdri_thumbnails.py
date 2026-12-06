#!/usr/bin/env python3
"""Create compact SDR previews from manifested HDRI source files; never modify originals."""
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VIEW = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / 'simulation_pipeline/batch6_media/BATCH6-MANIFEST.json'
OUT = VIEW / 'public/thumbs/hdr'

def slug(text: str) -> str:
    return re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')

OUT.mkdir(parents=True, exist_ok=True)
records = json.loads(MANIFEST.read_text(encoding='utf-8'))['records']
records = [r for r in records if r.get('kind') == 'hdri']
created = skipped = 0
for record in records:
    source = next((ROOT / 'simulation_pipeline/batch6_media' / f for f in record.get('files', []) if f.lower().endswith('.hdr')), None)
    if not source or not source.is_file():
        print(f"Skip missing HDRI: {record['id']}")
        skipped += 1
        continue
    dest = OUT / f"{slug(record['id'])}.jpg"
    command = [
        'ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', str(source),
        '-vf', 'format=gbrpf32le,tonemap=tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,scale=480:240',
        '-frames:v', '1', '-q:v', '7', str(dest)
    ]
    try:
        subprocess.run(command, check=True)
        created += 1
    except (subprocess.CalledProcessError, FileNotFoundError) as exc:
        print(f"Skip HDRI {record['id']}: {exc}")
        dest.unlink(missing_ok=True)
        skipped += 1
print(f"Created {created} HDRI previews; {skipped} skipped.")

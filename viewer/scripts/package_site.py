#!/usr/bin/env python3
"""Add the viewer's source metadata and only explicitly indexed local preview files to dist."""
import json, shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
VIEW=Path(__file__).resolve().parents[1]
DIST=VIEW/'dist'
idx=json.loads((DIST/'catalog-index.json').read_text())
paths=set()
for a in idx['records']:
    # Earlier batches remain searchable metadata, but their model binaries are
    # intentionally not copied into the Pages artifact.
    if a.get('batch') in (6, 7, 8):
        paths.update(a.get('files',[]))
        if a.get('previewPath'): paths.add(a['previewPath'])
        if a.get('thumbnailPath'): paths.add(a['thumbnailPath'])
for p in sorted(paths):
    # Vite copies public files into dist; thumbnails are listed explicitly for package scope.
    src=(VIEW/'public'/p) if p.startswith('thumbs/') else (ROOT/p)
    if src.is_file():
        dest=DIST/p; dest.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(src,dest)
# Preserve full-record references and their originating manifests.
for p in ['metadata/AUDITED-CATALOG.json','metadata/AUDITED-CATALOG.jsonl','metadata/MASTER-MANIFEST.json','metadata/VERIFICATION-REPORT.json','simulation_pipeline/SIMULATION-MANIFEST.json','simulation_pipeline/SIMULATION-MANIFEST.jsonl','simulation_pipeline/SIMULATION-SCHEMA.json','simulation_pipeline/batch6_media/BATCH6-MANIFEST.json','simulation_pipeline/batch7_dynamic/BATCH7-MANIFEST.json','simulation_pipeline/batch8_rigid_bodies/BATCH8-MANIFEST.json']:
    src=ROOT/p; dest=DIST/p; dest.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(src,dest)
print(f'Packed {len(paths)} Batch 6–8 referenced files/thumbnails; earlier binary assets and release ZIP excluded.')

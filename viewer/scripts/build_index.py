#!/usr/bin/env python3
"""Build a compact, normalized browser index from the repository's source manifests."""
import json, re
from pathlib import Path
from urllib.parse import urlparse

ROOT=Path(__file__).resolve().parents[2]
VIEW=Path(__file__).resolve().parents[1]
OUT=VIEW/'public'/'catalog-index.json'

def read(path): return json.loads((ROOT/path).read_text(encoding='utf-8'))
def slug(s): return re.sub(r'[^a-z0-9]+','-',s.lower()).strip('-')
def fmt(path):
    s=Path(path).suffix.lower().lstrip('.')
    return {'gltf':'glTF','glb':'GLB','fbx':'FBX','hdr':'HDR','jpg':'JPG','jpeg':'JPG','png':'PNG','obj':'OBJ','blend':'Blend'}.get(s,s.upper())
def safe_asset(path): return path.replace('\\','/')
def public_thumb(path):
    """Return a path only when its static image exists at its declared source."""
    if not path: return None
    source=(ROOT/path) if path.startswith('simulation_pipeline/') else (VIEW/'public'/path)
    return path if source.is_file() else None

SIM_BY_ID={r.get('assetId'):r for r in read('simulation_pipeline/SIMULATION-MANIFEST.json').get('records',[])}
def norm_audit(r):
    sr=r.get('sourceRecord',{}); ver=r.get('verified',{}); sim=r.get('simulation',{})
    simrec=SIM_BY_ID.get(r.get('assetId'),{}); taxonomy=simrec.get('taxonomy',{})
    files=sr.get('files',[]); model=next((x for x in files if Path(x).suffix.lower() in ('.gltf','.glb','.fbx','.obj')), '')
    batch=r.get('batch',0)
    return {'id':r.get('assetId',sr.get('id','unknown')),'name':sr.get('assetDir') or r.get('assetId','Unknown').split('/')[-1].replace('_',' ').title(),'batch':batch,
      'category':'dynamic character' if 'character' in sr.get('kind','') else ('animal' if 'animal' in sr.get('group','') else ('material' if 'material' in sr.get('kind','') else 'rigid-body prop')),
      'tags':[sr.get('group',''),sr.get('kind',''),sr.get('style','')]+taxonomy.get('labels',[]),'synonyms':taxonomy.get('synonyms',[]), 'sourcePack':simrec.get('relationships',{}).get('pack') or sr.get('source',''),'author':sr.get('author','Unknown'),'licence':sr.get('licence','Unknown'),'sourceUrl':sr.get('source',''),
      'format':fmt(model or (files[0] if files else '')),'fileSize':sr.get('bytes',0),'sha256':sr.get('sha256',{}).get(model,'') if isinstance(sr.get('sha256'),dict) else '',
      'verification':ver.get('status','unknown'),'animationEvidence':sim.get('animationEvidence',{}),'verifiedActions':sim.get('animationEvidence',{}).get('clipNamesVerified',[]),'sourceDeclaredActions':sim.get('actions',{}).get('sourceDeclared',[]),
      'physics':sim.get('simulation',{}),'warnings':r.get('warnings',[]),'limitations':[],'files':files,'previewPath':None,'maps':{},'thumbnailPath':None,'thumbnailLabel':None,'metadataSource':'metadata/AUDITED-CATALOG.json','metadataPointer':r.get('assetId',sr.get('id',''))}

records=[norm_audit(r) for r in read('metadata/AUDITED-CATALOG.json')]
# Batch 6: material thumbnails are their actual manifested diffuse maps; HDR cards
# use tone-mapped stills from the exact panorama (generated separately by FFmpeg).
b6=read('simulation_pipeline/batch6_media/BATCH6-MANIFEST.json')
for r in b6['records']:
    files=[safe_asset('simulation_pipeline/batch6_media/'+x) for x in r.get('files',[])]
    is_hdri=r.get('kind')=='hdri'; maps={}
    if not is_hdri:
        for f in files:
            low=f.lower()
            if 'diffuse' in low or '_diff_' in low: maps['diffuse']=f
            elif 'normal' in low or '_nor_' in low: maps['normal']=f
            elif 'roughness' in low or '_rough' in low: maps['roughness']=f
            elif '_arm_' in low: maps['arm']=f
    thumbnail=public_thumb(f'thumbs/hdr/{slug(r["id"])}.jpg') if is_hdri else maps.get('diffuse')
    records.append({'id':r['id'],'name':r['name'],'batch':6,'category':'HDRI' if is_hdri else 'material','tags':r.get('tags',[]),'synonyms':[],'sourcePack':r.get('sourcePool',''),'author':r.get('author','Unknown'),'licence':r.get('licence','Unknown'),'sourceUrl':r.get('source',''),'format':'HDR' if is_hdri else 'JPG','fileSize':r.get('bytes',0),'sha256':r.get('sha256',''),'verification':'verified','animationEvidence':{},'verifiedActions':[],'sourceDeclaredActions':[],'physics':{},'warnings':[],'limitations':[],'files':files,'previewPath':next((p for p in files if p.lower().endswith('.hdr')),None),'maps':maps,'thumbnailPath':thumbnail,'thumbnailLabel':'HDR environment preview' if is_hdri else ('Diffuse texture map' if thumbnail else None),'metadataSource':'simulation_pipeline/batch6_media/BATCH6-MANIFEST.json','metadataPointer':r['id'],'resolution':r.get('resolution','')})
# Batch 7: FBX stays explicitly unsupported. Some source packs supply a real
# animated pack-preview image; identify it as a pack preview, never a per-file render.
b7=read('simulation_pipeline/batch7_dynamic/BATCH7-MANIFEST.json')
pack_preview={
 'lowpoly-animated-knight':'simulation_pipeline/batch7_dynamic/extract/lowpoly-animated-knight/Preview.gif',
 'animated-lowpoly-dinosaurs':'simulation_pipeline/batch7_dynamic/extract/animated-lowpoly-dinosaurs/Dinosaur Animated Pack - Dec 2018/Preview.gif',
 'lowpoly-animated-fish':'simulation_pipeline/batch7_dynamic/extract/lowpoly-animated-fish/Preview.jpg',
 'lowpoly-robot':'simulation_pipeline/batch7_dynamic/extract/lowpoly-robot/Preview.gif',
 'animated-easy-enemies':'simulation_pipeline/batch7_dynamic/extract/animated-easy-enemies/Easy Animated Enemy Pack - Jan 2019/Preview.png',
}
for r in b7['records']:
    path=safe_asset('simulation_pipeline/batch7_dynamic/'+r.get('file',''))
    cat='animal' if '/animals/' in r.get('file','') else ('animation clip' if r.get('category')=='clips' else 'dynamic character')
    pack=Path(urlparse(r.get('source','')).path).name.lower()
    thumb=public_thumb(pack_preview.get(pack,''))
    records.append({'id':r['id'],'name':r['name'],'batch':7,'category':cat,'tags':[r.get('category',''),r.get('sourcePool','')],'synonyms':[],'sourcePack':r.get('sourcePool',''),'author':r.get('author','Unknown'),'licence':r.get('licence','Unknown'),'sourceUrl':r.get('source',''),'format':fmt(path),'fileSize':r.get('bytes',0),'sha256':r.get('sha256',''),'verification':'verified' if r.get('sha256') else 'unknown','animationEvidence':{'verified':r.get('fileVerifiedAnimations',[]),'sourceDeclared':r.get('sourceDeclaredActions',[]),'rigExpected':r.get('rigExpected'),'skeletonCount':r.get('skeletonCount'),'rootMotion':r.get('rootMotion')},'verifiedActions':r.get('fileVerifiedAnimations',[]),'sourceDeclaredActions':r.get('sourceDeclaredActions',[]),'physics':{},'warnings':r.get('warnings',[]),'limitations':['FBX preview is intentionally unsupported in this viewer; animation data is not asserted unless verified.'],'files':[path],'previewPath':None,'maps':{},'thumbnailPath':thumb,'thumbnailLabel':'Source pack preview' if thumb else None,'metadataSource':'simulation_pipeline/batch7_dynamic/BATCH7-MANIFEST.json','metadataPointer':r['id']})
# Batch 8: the card image is a headless render of this exact, individually hosted glTF/GLB.
b8=read('simulation_pipeline/batch8_rigid_bodies/BATCH8-MANIFEST.json')
for r in b8['records']:
    files=[safe_asset('simulation_pipeline/batch8_rigid_bodies/'+x) for x in r.get('files',[])]
    model=next((p for p in files if p.lower().endswith(('.gltf','.glb'))),None)
    physics=r.get('physics',{})
    thumb=public_thumb(f'thumbs/models/{slug(r["id"])}.jpg') if model else None
    records.append({'id':r['id'],'name':r['name'],'batch':8,'category':'rigid-body prop','tags':r.get('tags',[])+list(r.get('category',[])),'synonyms':[],'sourcePack':r.get('sourcePool',''),'author':r.get('author','Unknown'),'licence':r.get('licence','Unknown'),'sourceUrl':r.get('source',''),'format':fmt(model or ''),'fileSize':r.get('bytes',0),'sha256':r.get('sha256',{}).get(model,'') if isinstance(r.get('sha256'),dict) else r.get('sha256',''),'verification':'verified' if r.get('sha256') else 'unknown','animationEvidence':{},'verifiedActions':[],'sourceDeclaredActions':[],'physics':physics,'warnings':r.get('warnings',[]),'limitations':[],'files':files,'previewPath':model,'maps':{},'thumbnailPath':thumb,'thumbnailLabel':'3D model render' if thumb else None,'metadataSource':'simulation_pipeline/batch8_rigid_bodies/BATCH8-MANIFEST.json','metadataPointer':r['id']})
# Earlier metadata-only entries deliberately remain indexed without invented previews.
for r in records:
    r['searchText']=' '.join([str(r.get(k,'')) for k in ('name','id','category','sourcePack','author','licence')]+r.get('tags',[])+r.get('synonyms',[])+r.get('verifiedActions',[])+r.get('sourceDeclaredActions',[])).lower()
    r['fileSize']=int(r.get('fileSize') or 0)
OUT.parent.mkdir(parents=True,exist_ok=True)
OUT.write_text(json.dumps({'schemaVersion':1,'generatedFrom':['metadata/AUDITED-CATALOG.json','simulation_pipeline/SIMULATION-MANIFEST.json','simulation_pipeline/batch6_media/BATCH6-MANIFEST.json','simulation_pipeline/batch7_dynamic/BATCH7-MANIFEST.json','simulation_pipeline/batch8_rigid_bodies/BATCH8-MANIFEST.json'],'total':len(records),'previewableBatches':[6,7,8],'records':records},ensure_ascii=False,separators=(',',':')),encoding='utf-8')
print(f'Generated {OUT} ({len(records)} records, {OUT.stat().st_size:,} bytes)')

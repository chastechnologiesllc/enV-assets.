#!/usr/bin/env node
// Render only manifested glTF/GLB records; source model files remain read-only.
import { spawn, spawnSync } from 'node:child_process';
import { setTimeout as sleep } from 'node:timers/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import fs from 'node:fs/promises';

const VIEW=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const ROOT=path.resolve(VIEW,'..');
const MANIFEST=path.join(ROOT,'simulation_pipeline/batch8_rigid_bodies/BATCH8-MANIFEST.json');
const OUT=path.join(VIEW,'public/thumbs/models');
const PORT=8765;
const slug=value=>value.toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'');
const server=spawn('python3',['-m','http.server',String(PORT),'--bind','127.0.0.1'],{cwd:ROOT,stdio:'ignore'});
try{
 await fs.mkdir(OUT,{recursive:true});
 let ready=false;
 for(let i=0;i<100;i++){try{await fetch(`http://127.0.0.1:${PORT}/viewer/thumbnail-renderer.html`);ready=true;break}catch{await sleep(100)}}
 if(!ready)throw new Error(`Local source-asset HTTP server did not start on ${PORT}`);
 const records=JSON.parse(await fs.readFile(MANIFEST,'utf8')).records;
 const limitArg=process.argv.find(x=>x.startsWith('--limit='));
 const limit=limitArg?Number(limitArg.split('=')[1]):Infinity;
 let models=records.map(r=>({id:r.id,path:r.files.find(f=>/\.(gltf|glb)$/i.test(f))})).filter(r=>r.path);
 if(process.argv.includes('--missing-only')){
  const present=await Promise.all(models.map(async r=>{try{await fs.stat(path.join(OUT,`${slug(r.id)}.jpg`));return true}catch{return false}}));
  models=models.filter((_,index)=>!present[index]);
 }
 models=models.slice(0,limit);
 const chromium=process.env.CHROMIUM||'chromium';
 let rendered=0,failed=0;
 for(const [i,item] of models.entries()){
  const dest=path.join(OUT,`${slug(item.id)}.jpg`);
  const url=`http://127.0.0.1:${PORT}/viewer/thumbnail-renderer.html?model=${encodeURIComponent('simulation_pipeline/batch8_rigid_bodies/'+item.path)}`;
  const args=['--headless=new','--no-sandbox','--disable-dev-shm-usage','--no-first-run','--disable-default-apps','--disable-background-timer-throttling','--enable-webgl','--ignore-gpu-blocklist','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--window-size=500,320','--virtual-time-budget=8000',`--screenshot=${dest}`,'--user-data-dir=/tmp/env-assets-thumb-profile',url];
  const result=spawnSync(chromium,args,{cwd:ROOT,encoding:'utf8',timeout:30000,stdio:'ignore'});
  const stat=await fs.stat(dest).catch(()=>null);
  if(result.status===0&&stat?.size>1000){rendered++;console.log(`Rendered ${i+1}/${models.length}: ${item.id} (${Math.round(stat.size/1024)} KB)`)}
  else{failed++;await fs.rm(dest,{force:true});console.error(`Failed ${item.id}: ${result.error?.message||`Chromium exit ${result.status}`}`)}
 }
 console.log(`Finished: ${rendered} rendered, ${failed} unavailable, ${models.length} manifested models.`);
}catch(error){console.error(error);process.exitCode=1}
finally{server.kill('SIGTERM')}

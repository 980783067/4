import concurrent.futures, hashlib,json,pathlib,subprocess
root=pathlib.Path(__file__).resolve().parent
(root/'assets/pbr').mkdir(parents=True,exist_ok=True)
asset='metal_plate'
d=json.loads(subprocess.check_output(['curl','-fsSL','--max-time','20','https://api.polyhaven.com/files/'+asset]))
def fetch(k):
 v=d[k]['1k']['jpg']; p=root/'assets/pbr'/pathlib.Path(v['url']).name
 if not p.exists() or hashlib.md5(p.read_bytes()).hexdigest()!=v['md5']:
  p.write_bytes(subprocess.check_output(['curl','-fsSL','--max-time','40',v['url']]))
 assert hashlib.md5(p.read_bytes()).hexdigest()==v['md5']
 return {'map':k,'file':p.name,'md5':v['md5'],'url':v['url']}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as e: rows=list(e.map(fetch,['Diffuse','nor_gl','Metal','Rough']))
(root/'assets/pbr/manifest.json').write_text(json.dumps({'source':'Poly Haven','license':'CC0','asset':asset,'files':rows},indent=2))
print('PBR_MAPS_OK',len(rows))

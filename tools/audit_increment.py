import json,re
from pathlib import Path
root=Path('.')
pool=json.loads((root/'sources/05-播客转写/_规则池.json').read_text(encoding='utf-8'))['rules']
for b in range(96,107):
 f=root/f'sources/05-播客转写/_规则候选/batch-{b}.md'
 pref=f'B{b}-'
 if f.exists():
  t=f.read_text(encoding='utf-8')
  cards=re.findall(rf'^#{{2,4}}\s+(?:[A-E]\d+\s·\s*)?{pref}\d{{3}}',t,re.M)
  print(f'batch-{b}: file={f.stat().st_size}B cards={len(cards)} pool={sum(1 for r in pool if r.get("key","").startswith(pref))}')
 else: print(f'batch-{b}: MISSING pool={sum(1 for r in pool if r.get("key","").startswith(pref))}')
au=root/'sources/05-播客转写/audio_txt'
print('clean files',len(list(au.glob('*._clean.txt'))))
for x in json.loads((root/'research/_新期manifest.json').read_text(encoding='utf-8')):
 print(x['title'],x['oid'], 'clean',len(list(au.glob(x['oid']+'*._clean.txt'))))
print('watermark',json.loads((root/'research/_归并水位线.json').read_text(encoding='utf-8')))

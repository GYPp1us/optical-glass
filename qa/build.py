"""Produce the offline, self-contained Playground from the exact tested source files."""
from pathlib import Path
from hashlib import sha256
from shutil import copyfile
root=Path(__file__).resolve().parents[1]
s=(root/('demo.html' if (root/'demo.html').exists() else 'index.html')).read_text(encoding='utf8')
for name,tpl,tag in [('material.css','<link rel="stylesheet" href="optical-glass/{}">','style'),('optical-glass.js','<script src="optical-glass/{}"></script>','script')]:
 ref=tpl.format(name)
 assert s.count(ref)==1,ref
 s=s.replace(ref,'<'+tag+'>\n'+(root/'optical-glass'/name).read_text(encoding='utf8')+'\n</'+tag+'>')
out=root/'proof/Optical-Glass-Playground.html'
out.parent.mkdir(parents=True,exist_ok=True)
out.write_bytes(s.encode())
for name in ('LICENSE', 'NOTICE'):
    copyfile(root / name, out.parent / name)
print(out.name,out.stat().st_size,sha256(out.read_bytes()).hexdigest())

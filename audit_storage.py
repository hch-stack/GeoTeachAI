"""Logical size of the committed checkout, independent of packfile compression."""
from collections import Counter, defaultdict
import json
import subprocess

def audit():
    entries=subprocess.check_output(['git','ls-tree','-rzl','HEAD']).decode().split('\0')
    sizes=Counter()
    paths=defaultdict(list)
    for line in filter(None,entries):
        attrs,name=line.split('\t',1)
        mode,kind,oid,n=attrs.split()
        if kind!='blob':continue
        sizes[name.split('/',1)[0] if '/' in name else '.']+=int(n)
        paths[(oid,int(n))].append(name)
    repeats=[dict(files=v,extra_bytes=n*(len(v)-1)) for (_,n),v in paths.items() if len(v)>1]
    return dict(bytes=sum(sizes.values()),budget=700_000_000,duplicate_bytes=sum(r['extra_bytes'] for r in repeats),
                duplicates=repeats,directories=dict(sizes.most_common()))

if __name__=='__main__':print(json.dumps(audit(),ensure_ascii=False,indent=2))

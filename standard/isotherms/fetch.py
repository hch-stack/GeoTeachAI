"""Extract just the relevant CHELSA tiles using HTTP ranges. Optional refresh."""
from pathlib import Path
from urllib.request import Request,urlopen
import io
import numpy as np
from PIL import Image
import imagecodecs
import json,hashlib
base='https://zhc-c.s3.cloud.switch.ch/chelsa02/chelsa/global/climatologies/tas/1981-2010/'
def block(start,count):
    with urlopen(Request(url,headers={'Range':f'bytes={start}-{start+count-1}'}),timeout=45) as r:
        assert r.status==206 and r.headers['Content-Range'].startswith(f'bytes {start}-')
        return r.read(count)
output={}
for m in ['01','07']:
    url=base+'CHELSA_tas_'+m+'_1981-2010_V.2.1.tif'
    Image.MAX_IMAGE_PIXELS=1000000000
    a=Image.open(io.BytesIO(block(0,65536)))
    t=a.tag_v2
    assert a.size==(43200,20880) and t[317]==2 and t[259]==5 and int(t[42113])==65535
    assert '0.1000000' in t[42112] and 'variable_unit">K' in t[42112]
    west,north=t[33922][3:5]
    step=t[33550][0]
    tiles=[]
    for row in [13,14]:
        j=row*85+70
        raw=block(t[324][j],t[325][j])
        z=np.frombuffer(imagecodecs.lzw_decode(raw),dtype='<u2').reshape(512,512)
        tiles.append(np.cumsum(z,axis=1,dtype=np.uint16))
    z=np.vstack(tiles)[380:812,90:430]
    assert 2400<z.min()<3000 and z[z!=65535].max()<3200
    print(m,z.shape,z.min(),z[z!=65535].max(),(z!=65535).sum())
    output[m]=dict(url=url,x=west+(70*512+90.5)*step,y=north-(13*512+380.5)*step,step=step,values=z.tolist())
Path(__file__).with_name('sample.json').write_text(json.dumps(output,separators=(',',':')))

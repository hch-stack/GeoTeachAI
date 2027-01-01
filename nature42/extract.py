"""Optional provenance replay only. Supply four downloaded files as arguments.
Pillow 13, numpy 2.3, netCDF4 1.7.6. Publishing never imports this file.
"""
from pathlib import Path
import gzip, hashlib, io, sys, zipfile
import netCDF4
import numpy as np
from PIL import Image

HASHES = [
    'bb84453d4541f1a0bc5a804ead83f483c19ce70f16a5197f6d3a7b6a63e65562',
    '40e957d5085bb21ffdb3cbcda1f0fca4c75e2981a6a98ae48ea9fefc72e31c71',
    'c2087dfdd414ef85884f3d1e815c18b221b370d4f0d647f0f9b8ef4934a9e5b8',
    'c6dd23b746c847e9069d5b351be5f88267d6d4bb77d8b1d63c0e8ba598aadea9'
]

def save(key, arr, limits=None):
    if limits:
        arr=np.where(np.isfinite(arr)&(arr>=0),1+np.searchsorted(limits,arr,'right'),0)
    print(key,arr.shape,np.unique(arr,return_counts=True))
    np.savetxt(Path(__file__).parent/(key+'.txt'),arr,fmt='%d',delimiter='')

if __name__=='__main__':
    kg,pr,tw,au=sys.argv[1:]
    if [hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in sys.argv[1:]]!=HASHES:
        raise ValueError('Source version mismatch')
    with zipfile.ZipFile(kg) as z:
        img=Image.open(io.BytesIO(z.read('1991_2020/koppen_geiger_0p1.tif')))
        codes=np.array(img.crop((1600,510,2350,1270)))
        # 0 missing, 1 Af/Am, 2 Aw, 3 BW, 4 BS, 5 Cs, 6 Cw/Cf, 7 D/E
        save('africa',np.array([0,1,1,2,3,3,4,4]+[5]*3+[6]*6+[7]*14)[codes])
    with zipfile.ZipFile(pr) as z, netCDF4.Dataset('x',memory=z.read('1991_2020/ensemble_mean_0p5.nc')) as ds:
        arr=ds['precipitation'][:,200:270,582:670].filled(np.nan).astype('float64')
        save('australia',arr.sum(axis=0),[250,500,750,1000,1500])
    with Image.open(gzip.open(tw)) as img:
        save('taiwan',np.array(img.crop((5980,490,6045,570))),[10,20,40,80,160])
    with Image.open(au) as img:
        save('australia2024',np.array(img.crop((5820,1200,6700,1900))),[250,500,750,1000,1500])

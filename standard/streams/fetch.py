"""Optional refresh. Review differences before committing a new NOAA snapshot."""
from urllib.parse import quote
from urllib.request import urlopen
from pathlib import Path
import csv,io
D=Path(__file__).parent
base='https://erddap.aoml.noaa.gov/gdp/erddap/griddap/drifter_'
def query(box,months):
    west,east,south,north,step=box
    sel=('[0:6:6]' if months else '')+f'[({west+.125}):{step}:({east})][({south+.125}):{step}:({north})]'
    return base+('monthly' if months else 'annual')+'means.csv?'+quote('U'+sel+',V'+sel,safe='(),:')
areas={'monsoon':(48,98,-5,25,10),'oyashio':(137,163,32,52,4),'labrador':(-65,-39,41,61,4),'counter':(-165,-115,-5,15,8)}
if __name__=='__main__':
    for key,box in areas.items():
        url=query(box,key=='monsoon')
        data=urlopen(url,timeout=45).read()
        print(key,len(data),data[:140],flush=True)
        assert data.startswith(b'ClimatologicalMonth' if key=='monsoon' else b'longitude')
        (D/(key+'.txt')).write_bytes(data)

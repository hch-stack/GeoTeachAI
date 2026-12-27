"""Grid gradients and indexed point-to-line approximations in a local tangent plane."""
import math,array,sys,json
from pathlib import Path
from functools import lru_cache
D=111.19508

def terrain(g,x,y):
    if 'zoom' in g:
        if abs(y)>85.05112878:return None
        size=256*(2**g['zoom'])
        i=math.floor((x+180)/360*size)-g['left']
        j=math.floor((1-math.asinh(math.tan(math.radians(y)))/math.pi)*size/2)-g['top']
        if i<0:i+=size
    else:
        i=math.floor((x-g['x0'])/g['step']+.5+1e-9)
        j=math.floor((y-g['y0'])/g['step']+.5+1e-9)
        if g['width']*g['step']==360:i%=g['width']
    if 0<=i<g['width'] and 0<=j<g['height']:
        z=g['values'][j*g['width']+i]
        if z!=g['nodata']:return z

def detail():
    g=json.loads(Path('tile-info.json').read_bytes())
    a=array.array('h')
    a.frombytes(Path('heights.bin').read_bytes())
    if sys.byteorder!='little':a.byteswap()
    assert len(a)==g['height']*g['width']
    return dict(g,values=a,nodata=-32768)

def gradient(g,x,y):
    if g is None or abs(y)>=89.75 or terrain(g,x,y) is None:return None,None
    c=math.cos(math.radians(y))
    if 'zoom' in g:
        dx=360/(256*2**g['zoom'])
        dy=dx*c
    else:dx=dy=g['step']
    l,r,s,n=[terrain(g,a,b) for a,b in [(x-dx,y),(x+dx,y),(x,y-dy),(x,y+dy)]]
    if None in (l,r,s,n):return None,None
    east=(r-l)/(2000*D*dx*c)
    north=(n-s)/(2000*D*dy)
    rate=math.hypot(east,north)
    return round(math.degrees(math.atan(rate)),4),round(math.degrees(math.atan2(-east,-north))%360,2)%360 if rate else None

@lru_cache(None)
def index(paths,key):
    step=.05 if key=='streams' else 1
    bins={}
    for line in paths(key):
        for (a,b),(c,d) in zip(line,line[1:]):
            c=a+(c-a+180)%360-180
            for i in range(math.floor(min(a,c)/step),math.floor(max(a,c)/step)+1):
                for j in range(math.floor(min(b,d)/step),math.floor(max(b,d)/step)+1):
                    bins.setdefault((i%round(360/step),j),[]).append((a,b,c,d))
    return step,bins

def river(paths,key,x,y):
    if abs(y)>=80 or key=='streams' and not (119<=x<=123 and 21<=y<=26):return None
    step,bins=index(paths,key)
    cos=math.cos(math.radians(y))
    for radius in ([2,10,50,100] if key=='streams' else [100,500]):
        h=radius/D
        shortest=math.inf
        for i in range(math.floor((x-h/cos)/step),math.floor((x+h/cos)/step)+1):
            for j in range(math.floor((y-h)/step),math.floor((y+h)/step)+1):
                for a,b,c,d in bins.get((i%round(360/step),j),()):
                    u,v=((a-x+180)%360-180)*cos,b-y
                    dx,dy=(c-a)*cos,d-b
                    p=max(0,min(1,-(u*dx+v*dy)/(dx*dx+dy*dy or 1)))
                    shortest=min(shortest,math.hypot(u+p*dx,v+p*dy)*D)
        if shortest<=radius:return shortest
    return None

TERRAIN_CREDIT='* ArcticDEM terrain data DEM(s) were created from DigitalGlobe, Inc., imagery and funded under National Science Foundation awards 1043681, 1559691, and 1542736; * Australia terrain data © Commonwealth of Australia (Geoscience Australia) 2017; * Austria terrain data © offene Daten Österreichs – Digitales Geländemodell (DGM) Österreich; * Canada terrain data contains information licensed under the Open Government Licence – Canada; * Europe terrain data produced using Copernicus data and information funded by the European Union - EU-DEM layers; * Global ETOPO1 terrain data U.S. National Oceanic and Atmospheric Administration * Mexico terrain data source: INEGI, Continental relief, 2016; * New Zealand terrain data Copyright 2011 Crown copyright (c) Land Information New Zealand and the New Zealand Government (All rights reserved); * Norway terrain data © Kartverket; * United Kingdom terrain data © Environment Agency copyright and/or database right 2015. All rights reserved; * United States 3DEP (formerly NED) and global GMTED2010 and SRTM terrain data courtesy of the U.S. Geological Survey.'

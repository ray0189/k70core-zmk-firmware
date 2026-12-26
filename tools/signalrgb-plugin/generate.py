"""Join calibrated positions to Corsair's physical LED tables."""
from pathlib import Path
import json, struct, hashlib
here = Path(__file__).resolve().parent
stock = (here.parents[1]/'firmware/stock/stock.bin').read_bytes()
assert hashlib.sha256(stock).hexdigest()=='b9420c35a4d0a9a056bd688ee71c9bf7525a0eb76c060a8db7f52a1e94eff8ae'
rom = bytes(0x8000)+stock
keys = list(json.loads((here.parent/'cal_out/mapping.json').read_text())['map'])
# Stock 6x17 layout, skipping unused positions and merging wide keys.
columns = [range(15),range(17),[*range(13),14,15,16],
           [*range(12),13],[0,*range(2,13),15],[0,1,2,4,7,8,9,10,14,15,16]]
codes = [rom[0x31e94+r*17+c] for r,row in enumerate(columns) for c in row]
assert len(keys)==len(codes)==85
def offsets(i):
    record = rom[0x313ac+i*7:0x313ac+i*7+7]
    assert record[-1]==1 and i<96
    a = [198*record[j]+record[j+1] for j in (0,2,4)]
    assert a == list(range(a[0],a[0]+3)) and a[-1]<396
    return a[0]
def lookup(code):
    n,p = struct.unpack_from('<II',rom,0x31fb0+8*code)
    assert n==1 and 0x3134c<=p<0x313ac
    return rom[p]
extra = {'Space':[0x77,0x76,0x74], 'RShift':[0x6e]}
layout = []
for key,code in zip(keys,codes):
    name,xy = key.split('@')
    x,y = map(float,xy.split(','))
    if name=='Space': x=6.75
    ids=[lookup(c) for c in [code]+extra.get(name,[])]
    if 78 in ids: ids.append(88)
    layout.append([name,[round(2*x),round(y)],list(map(offsets,ids))])
# ISO positions missing from the calibrated typing layout.
for name,pos,code in [('ISO backslash',[2,4],0x64),('ISO hash',[25,3],0x32),('ANSI backslash',[27,2],0x31)]:
    layout.append([name,pos,[offsets(lookup(code))]])
used = [v for _,_,group in layout for v in group]
assert len(set(used))==len(used)
assert len(set(tuple(row[1]) for row in layout))==len(layout)
print(len(layout),'positions',len(used),'outputs')
js=(here/'plugin.template').read_text().replace('LAYOUT_DATA',json.dumps(layout))
(here/'K70Core.js').write_text(js,encoding='ascii')
(here/'layout.json').write_text(json.dumps(layout,indent=2))

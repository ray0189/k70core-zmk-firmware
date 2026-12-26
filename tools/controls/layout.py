from pathlib import Path
import json,hashlib,re
root=Path(__file__).resolve().parents[2]
def generate(board):
    stock=(root/'firmware/stock/stock.bin').read_bytes()
    assert hashlib.sha256(stock).hexdigest()=='b9420c35a4d0a9a056bd688ee71c9bf7525a0eb76c060a8db7f52a1e94eff8ae'
    grid=stock[0x29e94:0x29e94+102]
    # Stock translator 0x29260 then 0x13714. International1..5 are
    # alternate regional switches. ISO uses both 0x32 and 0x64.
    hid=stock[0x32514:0x32614]
    names={**dict(enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ',4)),
           **dict(enumerate('N1 N2 N3 N4 N5 N6 N7 N8 N9 N0'.split(),30)),
           **dict(enumerate('RET ESC BSPC TAB SPACE MINUS EQUAL LBKT RBKT BSLH NUHS SEMI SQT GRAVE COMMA DOT FSLH CAPS'.split(),40)),
           **{58+i:'F'+str(i+1) for i in range(12)},
           **dict(enumerate('INS HOME PG_UP DEL END PG_DN RIGHT LEFT DOWN UP'.split(),73)),
           100:'NUBS',101:'K_APP',**dict(enumerate('LCTRL LSHFT LALT LGUI RCTRL RSHFT RALT RGUI'.split(),224))}
    special={0x7c:'Media',0x81:'Dial',0x7a:'FN'}
    def translate(code):
        if not code or hid[code] in range(0x87,0x8c) or hid[code]==0x31: return '-'
        if code in special: return special[code]
        return names[hid[code]]
    codes=[' '.join(translate(code) for code in grid[i:i+17]) for i in range(0,102,17)]
    # The stock consumer dispatch jump table verifies play/pause and mute.
    for code,usage in [(0x7c,205),(102,226),(103,233),(104,234)]:
        target=0xb7a2+2*stock[0xb7a2+code-102]
        assert stock[target:target+2]==bytes([usage,32])
    widths={'BSPC':200,'TAB':150,'CAPS':175,'RET':125,'LSHFT':125,'RSHFT':275,'SPACE':625,
            **dict.fromkeys('LCTRL LGUI LALT RALT FN K_APP RCTRL'.split(),125)}
    bind={'Media':'&kp C_PP','Dial':'&k70 1','FN':'&mo 1','LGUI':'&k70 2',
          }
    fn={'F1':'&kp SLCK','F2':'&tog 2','F3':'&k70 3','F4':'&k70 4','F5':'&kp C_STOP',
        'F6':'&kp C_PREV','F7':'&kp C_PP','F8':'&kp C_NEXT','F9':'&k70 5','F12':'&k70 6'}
    probes='Media Dial NUHS NUBS RSHFT RALT FN K_APP RCTRL LGUI'.split()
    rows=[]
    for r,line in enumerate(codes):
        assert len(line.split())==17
        x=0
        for c,name in enumerate(line.split()):
            if name=='-': continue
            if r==0:x=[0,200,300,400,500,650,750,850,950,1100,1200,1300,1400,1525,1625,1725][c]
            elif c>=14:x=1525+100*(c-14)
            if name=='RET':x=1375
            w=widths.get(name,100)
            y=0 if r==0 else 25+r*100

            pos=[x,y]
            if name=='RET':pos=[1375,225]
            code=grid[r*17+c]
            assert code
            rows.append(dict(name=name,row=r,col=c,stock=code,hid=hid[code],x=pos[0],y=pos[1],w=w,h=200 if name=='RET' else 100,
                base=bind.get(name,'&kp '+name),fn=fn.get(name,'&trans'),
                test='&kp F'+str(13+probes.index(name)) if name in probes else '&trans'))
            x+=w
    assert len(rows)==87 and len({(v['row'],v['col']) for v in rows})==87
    assert len(set(v['name'] for v in rows))==87
    for v in rows:
        if v['name']=='B':assert (v['row'],v['col'])==(4,6)
        if v['name']=='L':assert (v['row'],v['col'])==(3,9)
    (board/'controls.json').write_text(json.dumps(rows,indent=2))
    p=board/'k70core.dts'
    rc=' '.join('RC({row},{col})'.format(**v) for v in rows)
    s,n=re.subn(r'map\s*=\s*<\s*RC\(.*?>;', 'map = <'+rc+'>;',p.read_text(),flags=re.S)
    assert n==1
    p.write_text(s.replace('85 keys','87 positions')+"""
/ { behaviors { k70: k70_controls {
    compatible = "corsair,k70-controls";
    #binding-cells = <1>;
    display-name = "K70 Controls";
}; }; };
""")
    s='#include <behaviors.dtsi>\n#include <dt-bindings/zmk/keys.h>\n/ { keymap { compatible="zmk,keymap";\n'
    for idx,(label,field) in enumerate([('UK','base'),('Fn','fn'),('Profile',None),('Test','test')]):
        s+='layer%d { display-name="%s"; bindings = <\n'%(idx,label)
        s+=' '.join(v[field] if field else '&trans' for v in rows)+'\n>; };\n'
    s+='}; combos { compatible="zmk,combos"; test_controls {timeout-ms=<80>; key-positions=<0 11>; bindings=<&tog 3>; }; }; };\n'
    (board/'k70core.keymap').write_text(s)
    return [v['name']+'@0,0' for v in rows],['&key_physical_attrs {w} {h} {x} {y} 0 0 0'.format(**v) for v in rows]

import hid,time
paths=[d['path'] for d in hid.enumerate(0x1d50,0x615e) if (d['usage_page'],d['usage'])==(0xff70,0x70)]
assert len(paths)==1
dev=hid.device()
dev.open_path(paths[0])
try:
    for seq,rgb in enumerate([(255,0,0),(0,255,0),(0,0,255)]):
        frame=bytes(rgb)*132
        for i in range(7):
            packet=bytes([0,75,55,seq,i])+frame[i*60:i*60+60].ljust(60,b'\0')
            written=dev.write(packet)
            if written!=65: raise IOError(written)
        print(rgb,'sent',flush=True)
        time.sleep(0.95)
finally:
    dev.close()

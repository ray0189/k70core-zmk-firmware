import sys,json,struct
from pathlib import Path
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'.analysis_lib'))
from unicorn import *
from unicorn.arm_const import *
# Addresses from build 5dcc010f1336 only. Replace the semaphore wakeup with bx lr.
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB|UC_MODE_MCLASS)
u.mem_map(0,0x40000)
u.mem_map(0x20000000,0x10000)
u.mem_write(0x8000,(root/'firmware/builds/final-5dcc010f1336.bin').read_bytes())
u.mem_write(0xe720,bytes.fromhex('7047'))
buf=0x20006000
def send(p):
    u.mem_write(buf,struct.pack('<BBHHHII',33,9,512,1,64,len(p),buf+16)+bytes(p))
    for r,v in [(UC_ARM_REG_SP,buf+0x1000),(UC_ARM_REG_LR,0x30001),(UC_ARM_REG_R1,buf),(UC_ARM_REG_R2,buf+8),(UC_ARM_REG_R3,buf+12)]:
        u.reg_write(r,v)
    u.emu_start(0xcb45,0x30000,count=5000)
    assert u.reg_read(UC_ARM_REG_PC)==0x30000
    return u.reg_read(UC_ARM_REG_R0)
packets=json.loads(Path(__file__).with_name('receiver-fixture.json').read_text())
assert send(packets[0][:-1]) and send(packets[2])
assert not send(packets[0]) and send(packets[3])
assert not any(u.mem_read(0x20001b94,396))
for p in packets[:7]: assert send(p)==0
want=bytearray(396)
for label,(x,y),indices in json.loads(Path(__file__).with_name('layout.json').read_text()):
    for i in indices: want[i:i+3]=bytes([x,y,255])
assert u.mem_read(0x20001b94,396)==want
assert not send(packets[7]) and u.mem_read(0x20001b94,396)==bytes([255])*396
print('PASS malformed, skipped chunk, complete frame, white release')

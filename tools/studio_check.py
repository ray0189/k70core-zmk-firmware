"""Run with the ZMK venv. Query only identity, lock and layout, never key events."""
import sys,time,tempfile
from pathlib import Path
import serial
from serial.tools.list_ports import comports
from grpc_tools import protoc
src=Path("C:/zmk/modules/msgs/zmk-studio-messages/proto/zmk")
with tempfile.TemporaryDirectory() as out:
    if protoc.main(["protoc","-I"+str(src),"--python_out="+out,*map(str,src.glob("*.proto"))]):
        raise RuntimeError("Studio protobuf compilation failed")
    sys.path.insert(0,out)
    import studio_pb2 as rpc
def request(port,n,**kwargs):
    data=rpc.Request(request_id=n,**kwargs).SerializeToString()
    assert not set(data).intersection([171,172,173])
    port.write(b'\xab'+data+b'\xad')
    deadline=time.monotonic()+4
    buf=None
    escaped=False
    while time.monotonic()<deadline:
        b=port.read(1)
        if not b: continue
        if escaped:
            buf.extend(b)
            escaped=False
        elif b==b'\xab': buf=bytearray()
        elif buf is None: continue
        elif b==b'\xac': escaped=True
        elif b==b'\xad':
            r=rpc.Response.FromString(bytes(buf)).request_response
            if r.request_id==n: return r
            buf=None
        else: buf.extend(b)
    raise TimeoutError('Studio RPC timeout')
if __name__=='__main__':
    ports=[p.device for p in comports() if (p.vid,p.pid)==(0x1d50,0x615e)]
    if len(ports)!=1: sys.exit('Expected exactly one Studio port, found '+str(ports))
    with serial.Serial(ports[0],115200,timeout=.15,write_timeout=2) as port:
        time.sleep(.4)
        name=request(port,1,core=dict(get_device_info=True)).core.get_device_info.name
        assert name=='K70 CORE ZMK',name
        r=request(port,2,core=dict(get_lock_state=True)).core
        assert r.HasField('get_lock_state')
        print(port.port,name,'unlocked' if r.get_lock_state else 'locked')
        if r.get_lock_state:
            layouts=request(port,3,keymap=dict(get_physical_layouts=True)).keymap.get_physical_layouts
            layout=layouts.layouts[layouts.active_layout_index]
            print(layout.name,len(layout.keys),'positions')
            assert len(layout.keys)==(87 if '--controls' in sys.argv else 85)

import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build_final as bf
controls='--controls' in sys.argv
bf.BUILD=bf.ZMK/'build_k70_studio'
bf.DST_CFG=bf.ZMK/'config_studio'
if controls:
    bf.BUILD=bf.ZMK/'build_k70_controls'
    bf.DST_CFG=bf.ZMK/'config_controls'
    source=Path(__file__).resolve().parent/'controls'
    sys.path.insert(0,str(source))
bf.prep()
board=bf.DST_CFG/bf.BOARD
keys=list(json.loads((bf.CAL/'mapping.json').read_text())['map'])
assert len(keys)==85
widths=dict(Bksp=200,Tab=150,Caps=175,Enter=225,LShift=225,RShift=275,Space=625,
            LCtrl=125,LWin=125,LAlt=125,RAlt=125,RWin=125,Menu=125,RCtrl=125)
attrs=[]
for key in keys:
    label,xy=key.split('@')
    x,y=[round(float(v)*100) for v in xy.split(',')]
    attrs.append(f'&key_physical_attrs {widths.get(label,100)} 100 {x} {y} 0 0 0')
if controls:
    from layout import generate
    keys,attrs=generate(board)
p=board/'k70core.dts'
dts=p.read_text().replace('zmk,matrix-transform=&default_transform;', 'zmk,physical-layout=<&k70_layout>;')
assert 'reg=<0x8000 0x30000>;' in dts
dts=dts.replace('reg=<0x8000 0x30000>;', 'reg=<0x8000 0x28000>; }; storage_partition: partition@30000 { label="storage"; reg=<0x30000 0x8000>;')
p.write_text(dts+"""
&sram0 { reg = <0x20000000 0x10000>; };
&sram1 { status = "disabled"; };
&sram2 { status = "disabled"; };
#include <physical_layouts.dtsi>
/ {
    k70_layout: physical_layout {
        compatible = "zmk,physical-layout";
        display-name = "K70 CORE TKL";
        transform = <&default_transform>;
        kscan = <&kscan0>;
        keys = <
            """+'\n            '.join(attrs)+"""
        >;
    };
};
""")
p=board/'k70core.keymap'
positions=[next(i for i,k in enumerate(keys) if k.upper().startswith(label.upper()+'@')) for label in ['Esc','F12']]
p.write_text(p.read_text()+"""
/ { combos {
    compatible = "zmk,combos";
    studio_unlock {
        timeout-ms = <80>;
        key-positions = <"""+' '.join(map(str,positions))+""">;
        bindings = <&studio_unlock>;
    };
}; };
""")
with p.open('a') as f:
    f.write('/ { keymap {\n')
    for n in range(1,1 if controls else 4):
        f.write('spare%d { status = "disabled"; bindings = <'%n + '&trans '*85 + '>; };\n')
    f.write('}; };\n')
with (board/'k70core_defconfig').open('a') as f:
    f.write("""
CONFIG_K70_SIGNALRGB=y
CONFIG_USB_HID_DEVICE_COUNT=2
CONFIG_ZMK_STUDIO=y
CONFIG_ZMK_STUDIO_LOCKING=y
CONFIG_FLASH=y
CONFIG_FLASH_MAP=y
CONFIG_FLASH_PAGE_LAYOUT=y
CONFIG_FILE_SYSTEM=y
CONFIG_FILE_SYSTEM_LITTLEFS=y
CONFIG_FS_LITTLEFS_READ_SIZE=512
CONFIG_FS_LITTLEFS_PROG_SIZE=512
CONFIG_FS_LITTLEFS_CACHE_SIZE=512
CONFIG_SETTINGS_FILE=y
CONFIG_ZMK_BEHAVIOR_LOCAL_ID_TYPE_CRC16=y
CONFIG_SETTINGS_FILE_MAX_LINES=256
CONFIG_MAIN_STACK_SIZE=4096
CONFIG_ZMK_STUDIO_RPC_THREAD_STACK_SIZE=6144
CONFIG_ISR_STACK_SIZE=3072
""")
if controls:
    with (board/'k70core_defconfig').open('a') as f:
        f.write('\nCONFIG_SETTINGS_FILE_PATH="/settings/uk1"\nCONFIG_ZMK_HID_INDICATORS=y\nCONFIG_ZMK_POINTING=y\n')
run=bf.run
def studio_run(*args):
    if '-GNinja' in args: args+=('-DSNIPPET=studio-rpc-usb-uart',)
    if controls and '-GNinja' in args: args+=('-DDTS_ROOT='+source.as_posix(),'-DK70_CONTROLS_DIR='+source.as_posix())
    run(*args)
bf.run=studio_run
bf.build()
cfg=(bf.BUILD/'zephyr/.config').read_text().splitlines()
for opt in ['K70_SIGNALRGB=y','USB_HID_DEVICE_COUNT=2','ZMK_STUDIO=y','ZMK_STUDIO_TRANSPORT_UART=y','ZMK_STUDIO_LOCKING=y','SETTINGS_FILE=y','CHECK_BEFORE_READING=y','SRAM_SIZE=64']:
    assert 'CONFIG_'+opt in cfg,opt
bf.package()

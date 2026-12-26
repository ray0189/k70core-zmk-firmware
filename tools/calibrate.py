"""
K70 matrix CALIBRATION app (offline GUI, pure Tkinter -- no installs).

How it works (plain English):
  The calibration firmware makes every physical key type a unique token
  "r<rowidx>c<colidx>" + Enter. You run this app, it highlights ONE key at a
  time on a TKL picture, you press that physical key, the firmware types its
  coordinate, and the app records which electrical (row,col) that key is.
  Duplicates are flagged, you can skip/redo, progress saves, and Export writes
  the corrected ZMK k70core.dts (matrix-transform) + k70core.keymap.

  Controls are MOUSE-only (the keyboard is busy emitting coordinate tokens).
  Keep this window focused while pressing keys.

Run:  python -P tools/calibrate.py
Offline test (no keyboard): with the window focused, type e.g.  r4c9  then Enter
  -- it maps the current target just like the real firmware would.
"""
import json, re, glob, os, sys, tkinter as tk
from tkinter import messagebox
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILDS = ROOT / "firmware/builds"
OUT = Path(__file__).resolve().parent / "cal_out"
TOKEN_RE = re.compile(r"r(\d+)c(\d+)")

# ---- TKL physical layout: (id, label, zmk_code, x, y, width) in key-units ----
def _row(y, items, x0=0.0):
    out, x = [], x0
    for it in items:
        if isinstance(it, float):           # a gap
            x += it; continue
        label, code, w = it
        out.append((f"{label}@{x:.2f},{y}", label, code, x, y, w))
        x += w
    return out

U = lambda label, code, w=1.0: (label, code, w)
TKL = []
TKL += _row(0.0, [U("Esc","ESC"), 1.0, U("F1","F1"),U("F2","F2"),U("F3","F3"),U("F4","F4"), .5,
                  U("F5","F5"),U("F6","F6"),U("F7","F7"),U("F8","F8"), .5,
                  U("F9","F9"),U("F10","F10"),U("F11","F11"),U("F12","F12"), .25,
                  U("PrSc","PSCRN"),U("ScLk","SLCK"),U("Pause","PAUSE_BREAK")])
TKL += _row(1.25, [U("`","GRAVE"),U("1","N1"),U("2","N2"),U("3","N3"),U("4","N4"),U("5","N5"),
                   U("6","N6"),U("7","N7"),U("8","N8"),U("9","N9"),U("0","N0"),U("-","MINUS"),
                   U("=","EQUAL"),U("Bksp","BSPC",2.0), .25,
                   U("Ins","INS"),U("Home","HOME"),U("PgUp","PG_UP")])
TKL += _row(2.25, [U("Tab","TAB",1.5),U("Q","Q"),U("W","W"),U("E","E"),U("R","R"),U("T","T"),
                   U("Y","Y"),U("U","U"),U("I","I"),U("O","O"),U("P","P"),U("[","LBKT"),
                   U("]","RBKT"),U("\\","BSLH",1.5), .25,
                   U("Del","DEL"),U("End","END"),U("PgDn","PG_DN")])
TKL += _row(3.25, [U("Caps","CAPS",1.75),U("A","A"),U("S","S"),U("D","D"),U("F","F"),U("G","G"),
                   U("H","H"),U("J","J"),U("K","K"),U("L","L"),U(";","SEMI"),U("'","SQT"),
                   U("Enter","RET",2.25)])
TKL += _row(4.25, [U("LShift","LSHFT",2.25),U("Z","Z"),U("X","X"),U("C","C"),U("V","V"),
                   U("B","B"),U("N","N"),U("M","M"),U(",","COMMA"),U(".","DOT"),U("/","FSLH"),
                   U("RShift","RSHFT",2.75), 1.25, U("Up","UP")])
TKL += _row(5.25, [U("LCtrl","LCTRL",1.25),U("LWin","LGUI",1.25),U("LAlt","LALT",1.25),
                   U("Space","SPACE",6.25),U("RAlt","RALT",1.25),U("RWin","RGUI",1.25),
                   U("Menu","K_APP",1.25),U("RCtrl","RCTRL",1.25), .25,
                   U("Left","LEFT"),U("Down","DOWN"),U("Right","RIGHT")])


def load_meta():
    js = sorted(glob.glob(str(BUILDS / "cal-*.json")), key=os.path.getmtime)
    if not js:
        return {"rows":[0,1,2,3,4,6],"cols":[11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31],
                "anchors":{"B":[4,20],"L":[3,23]},"image":"(no cal build found)"}
    return json.loads(Path(js[-1]).read_text())


class Cal(tk.Tk):
    SCALE = 46
    PAD = 14
    def __init__(self):
        super().__init__()
        self.meta = load_meta()
        self.rows, self.cols = self.meta["rows"], self.meta["cols"]
        self.title("K70 matrix calibration")
        self.configure(bg="#111")
        self.keys = TKL
        self.map = {}          # keyid -> (row_idx, col_idx)
        self.idx = 0           # current target index
        self.buf = ""
        self.last_token = ""
        self.log = []          # recent received tokens
        # phantom columns: candidate pins that sit LOW and fire without a press
        # (P0_11=idx0, P0_12=idx1 -- LED-adjacent, not real key columns)
        self.ignore_cols = {0, 1}
        self._anchor_hint()
        self._build_ui()
        self.bind("<Key>", self.on_key)
        self.after(100, lambda: self.focus_force())
        self.redraw()

    def _anchor_hint(self):
        def idx(pin_row, pin_col):
            r = self.rows.index(pin_row) if pin_row in self.rows else "?"
            c = self.cols.index(pin_col) if pin_col in self.cols else "?"
            return f"r{r}c{c}"
        a = self.meta.get("anchors", {})
        self.hint = "  ".join(f"{k}->{idx(*v)}" for k, v in a.items())

    def _build_ui(self):
        w = int((19) * self.SCALE + 2 * self.PAD)
        self.canvas = tk.Canvas(self, width=w, height=int(6.6 * self.SCALE), bg="#111",
                                highlightthickness=0)
        self.canvas.pack(padx=8, pady=(8, 4))
        self.canvas.bind("<Button-1>", self.on_click)
        self.status = tk.Label(self, fg="#eee", bg="#111", font=("Consolas", 12), justify="left")
        self.status.pack(fill="x", padx=12)
        bar = tk.Frame(self, bg="#111"); bar.pack(pady=8)
        for txt, fn in [("Skip", self.skip), ("Back", self.back), ("Redo current", self.redo),
                        ("Save", self.save), ("Load", self.load), ("Export .dts/.keymap", self.export),
                        ("Reset all", self.reset)]:
            tk.Button(bar, text=txt, command=fn, bg="#333", fg="#eee",
                      activebackground="#555", relief="flat", padx=10, pady=4).pack(side="left", padx=4)

    # ---------- drawing ----------
    def rect(self, k):
        _id, label, code, x, y, wd = k
        s, p = self.SCALE, self.PAD
        return p + x * s, p + y * s, p + (x + wd) * s - 3, p + (y + 1) * s - 3

    def redraw(self):
        c = self.canvas; c.delete("all")
        for i, k in enumerate(self.keys):
            x0, y0, x1, y1 = self.rect(k)
            if i == self.idx:         fill, out = "#e8a13a", "#fff"   # current target
            elif k[0] in self.map:    fill, out = "#2f7d4f", "#2f7d4f"  # mapped
            else:                     fill, out = "#2a2a2a", "#444"
            c.create_rectangle(x0, y0, x1, y1, fill=fill, outline=out, width=2)
            c.create_text((x0+x1)/2, (y0+y1)/2-6, text=k[1], fill="#eee", font=("Segoe UI", 9, "bold"))
            if k[0] in self.map:
                r, col = self.map[k[0]]
                c.create_text((x0+x1)/2, (y0+y1)/2+9, text=f"{r},{col}", fill="#bfe", font=("Consolas", 8))
        self.update_status()

    def update_status(self):
        done = len(self.map)
        tot = len(self.keys)
        cur = self.keys[self.idx][1] if self.idx < tot else "(done)"
        usedcols = sorted({c for (_, c) in self.map.values()})
        colpins = [self.cols[c] for c in usedcols if 0 <= c < len(self.cols)]
        self.status.config(text=(
            f"firmware: {self.meta.get('image','?')}\n"
            f"PRESS physical key:  >>> {cur} <<<        mapped {done}/{tot}\n"
            f"last token: {self.last_token or '-'}        anchors to expect: {self.hint}\n"
            f"columns seen so far (pins): {colpins}\n"
            f"recent tokens: {' '.join(self.log[-10:])}"))

    # ---------- interaction ----------
    def on_key(self, e):
        if e.keysym == "Return":
            m = TOKEN_RE.search(self.buf)
            self.buf = ""
            if m:
                self.assign(int(m.group(1)), int(m.group(2)))
            return
        if e.char and e.char.isprintable():
            self.buf += e.char
            if len(self.buf) > 16:
                self.buf = self.buf[-16:]

    def assign(self, r, col):
        self.last_token = f"r{r}c{col}"
        self.log.append(self.last_token)
        self.log = self.log[-10:]
        if col in self.ignore_cols:
            self.last_token = f"r{r}c{col}  (ignored: phantom column)"
            self.update_status()
            return
        if self.idx >= len(self.keys):
            return
        # duplicate?
        for kid, rc in self.map.items():
            if rc == (r, col) and kid != self.keys[self.idx][0]:
                lbl = next(k[1] for k in self.keys if k[0] == kid)
                if not messagebox.askyesno("Duplicate",
                        f"({r},{col}) is already '{lbl}'. Reassign to '{self.keys[self.idx][1]}'?"):
                    return
                del self.map[kid]
                break
        self.map[self.keys[self.idx][0]] = (r, col)
        self.advance()

    def advance(self):
        n = len(self.keys)
        for step in range(1, n + 1):
            j = (self.idx + step) % n
            if self.keys[j][0] not in self.map:
                self.idx = j; self.redraw(); return
        self.idx = len(self.keys); self.redraw()
        messagebox.showinfo("Done", "All keys mapped. Click Export.")

    def on_click(self, e):
        for i, k in enumerate(self.keys):
            x0, y0, x1, y1 = self.rect(k)
            if x0 <= e.x <= x1 and y0 <= e.y <= y1:
                self.idx = i; self.redraw(); return

    def skip(self): self.advance()
    def back(self):
        self.idx = (self.idx - 1) % len(self.keys); self.redraw()
    def redo(self):
        self.map.pop(self.keys[self.idx][0], None); self.redraw()
    def reset(self):
        if messagebox.askyesno("Reset", "Clear all mappings?"):
            self.map.clear(); self.idx = 0; self.redraw()

    def save(self):
        OUT.mkdir(exist_ok=True)
        (OUT / "progress.json").write_text(json.dumps(
            {"map": {k: list(v) for k, v in self.map.items()}, "meta": self.meta}, indent=2))
        messagebox.showinfo("Saved", str(OUT / "progress.json"))
    def load(self):
        p = OUT / "progress.json"
        if p.exists():
            d = json.loads(p.read_text())
            self.map = {k: tuple(v) for k, v in d["map"].items()}
            self.advance(); self.redraw()

    # ---------- export ----------
    def export(self):
        OUT.mkdir(exist_ok=True)
        rows, cols = self.rows, self.cols
        # keep only columns actually used, remap to a compact col order
        used = sorted({c for (_, c) in self.map.values()})
        colpins = [cols[c] for c in used]
        remap = {old: new for new, old in enumerate(used)}
        # physical-order keys that are mapped
        mapped = [k for k in self.keys if k[0] in self.map]
        # dts
        col_lines = "\n".join(
            f"\t\t\t, <&gpio0 {p} (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>" for p in colpins[1:])
        tmap = " ".join(f"RC({self.map[k[0]][0]},{remap[self.map[k[0]][1]]})" for k in mapped)
        dts = f"""/* Generated by calibrate.py from hardware. {len(mapped)} keys, {len(colpins)} columns. */
/dts-v1/;
#include <nxp/nxp_lpc55S16_ns.dtsi>
#include <zephyr/dt-bindings/gpio/gpio.h>
#include <dt-bindings/zmk/matrix_transform.h>
/ {{
	model = "Corsair K70 CORE RGB TKL";
	compatible = "corsair,k70core";
	chosen {{ zephyr,sram=&sram0; zephyr,flash=&flash0; zephyr,code-partition=&slot0_partition;
		zephyr,flash-controller=&iap; zmk,kscan=&kscan0; zmk,matrix-transform=&default_transform; }};
	kscan0: kscan {{
		compatible = "zmk,kscan-gpio-matrix";
		poll-period-ms = <5>;
		diode-direction = "row2col";
		row-gpios = """ + "\n\t\t\t  ".join(
            [f"<&gpio0 {rp} (GPIO_ACTIVE_LOW | GPIO_OPEN_DRAIN)>" for rp in rows][:1]) + "".join(
            f"\n\t\t\t, <&gpio0 {rp} (GPIO_ACTIVE_LOW | GPIO_OPEN_DRAIN)>" for rp in rows[1:]) + f""";
		col-gpios = <&gpio0 {colpins[0]} (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>
{col_lines};
	}};
	default_transform: matrix_transform {{
		compatible = "zmk,matrix-transform";
		columns = <{len(colpins)}>;
		rows = <{len(rows)}>;
		map = < {tmap} >;
	}};
}};
zephyr_udc0: &usbhs {{ status="okay"; phy-handle=<&usbphy1>; }};
&usbphy1 {{ status="okay"; tx-d-cal=<5>; tx-cal-45-dp-ohms=<10>; tx-cal-45-dm-ohms=<10>; }};
&flash0 {{ partitions {{ compatible="fixed-partitions"; #address-cells=<1>; #size-cells=<1>;
	boot_partition: partition@0 {{ label="corsair-bootloader"; reg=<0x0 0x8000>; read-only; }};
	slot0_partition: partition@8000 {{ label="code"; reg=<0x8000 0x30000>; }}; }}; }};
"""
        binds = " ".join(f"&kp {k[2]}" for k in mapped)
        keymap = f"""/* Generated by calibrate.py. Physical order matches k70core.dts transform. */
#include <behaviors.dtsi>
#include <dt-bindings/zmk/keys.h>
/ {{ keymap {{ compatible="zmk,keymap"; default_layer {{ bindings = <
{binds}
>; }}; }}; }};
"""
        (OUT / "k70core.dts").write_text(dts, encoding="utf-8")
        (OUT / "k70core.keymap").write_text(keymap, encoding="utf-8")
        (OUT / "mapping.json").write_text(json.dumps(
            {"map": {k: list(v) for k, v in self.map.items()}, "columns_used_pins": colpins}, indent=2))
        messagebox.showinfo("Exported",
            f"{len(mapped)} keys, columns(pins)={colpins}\nWrote to {OUT}")


if __name__ == "__main__":
    Cal().mainloop()

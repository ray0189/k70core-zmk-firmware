"""Rebuild cal_out/k70core.keymap from verify.json (empirical ground truth).

For each physical key the verify pass recorded which keysym the firmware
actually sent. That keysym identifies the transform SLOT the physical key hits
(the slot whose current binding produces that keysym). We then set that slot's
binding to the physical key's intended code, so every physical key types its own
label. Keys that already matched are unchanged; slots with a conflict or no data
are left as-is and reported as stragglers for a targeted second pass.

Transform (k70core.dts) is NOT touched -- only the bindings order in the keymap.
Run: python -I tools/fix_keymap.py
"""
import json, sys
from pathlib import Path

CAL = Path(__file__).resolve().parent / "cal_out"
ver = json.loads((CAL / "verify.json").read_text())["keys"]
ver = {e["pos"]: e for e in ver}
N = len(ver)

# keysym (lowercased) -> ZMK code
KS2CODE = {
    "escape": "ESC", "grave": "GRAVE", "minus": "MINUS", "equal": "EQUAL", "backspace": "BSPC",
    "tab": "TAB", "bracketleft": "LBKT", "bracketright": "RBKT", "backslash": "BSLH",
    "caps_lock": "CAPS", "semicolon": "SEMI", "apostrophe": "SQT", "return": "RET",
    "shift_l": "LSHFT", "shift_r": "RSHFT", "comma": "COMMA", "period": "DOT", "slash": "FSLH",
    "control_l": "LCTRL", "control_r": "RCTRL", "super_l": "LGUI", "win_l": "LGUI",
    "super_r": "RGUI", "win_r": "RGUI", "alt_l": "LALT", "alt_r": "RALT", "space": "SPACE",
    "menu": "K_APP", "app": "K_APP", "left": "LEFT", "down": "DOWN", "right": "RIGHT", "up": "UP",
    "insert": "INS", "home": "HOME", "prior": "PG_UP", "delete": "DEL", "end": "END",
    "next": "PG_DN", "print": "PSCRN", "snapshot": "PSCRN", "scroll_lock": "SLCK",
    "pause": "PAUSE_BREAK",
}
for c in "QWERTYUIOPASDFGHJKLZXCVBNM":
    KS2CODE[c.lower()] = c
for n in range(10):
    KS2CODE[str(n)] = f"N{n}"

# current bindings in keymap/transform order
old = [ver[i]["code"] for i in range(N)]
new = old[:]  # start from current

# propose: physical key i hits slotج where old[slot]==code(got); set new[slot]=intended
proposals = {}   # slot -> set of proposed codes
for i in range(N):
    got = ver[i]["got"]
    if got in ("(skipped)", ""):
        continue
    tcode = KS2CODE.get(got.lower())
    if tcode is None:
        continue
    slots = [j for j in range(N) if old[j] == tcode]
    if len(slots) != 1:
        continue
    proposals.setdefault(slots[0], set()).add(ver[i]["code"])

applied, conflicts = [], []
for slot, codes in proposals.items():
    if len(codes) == 1:
        c = next(iter(codes))
        if new[slot] != c:
            applied.append((slot, old[slot], c))
        new[slot] = c
    else:
        conflicts.append((slot, old[slot], sorted(codes)))

# stragglers: physical keys whose correct binding we could NOT establish
fixed_slots = {s for s, _, _ in applied}
stragglers = []
for i in range(N):
    got = ver[i]["got"]
    if ver[i]["match"]:
        continue
    # this physical key is wrong; is its target slot now carrying its code?
    # (its slot = where old==code(got)); only "fixed" if that slot got set to its code)
    stragglers.append((i, ver[i]["label"], ver[i]["code"], got))

print(f"slots changed: {len(applied)}")
for s, o, c in sorted(applied):
    print(f"   slot{s:2}  {o:<12} -> {c}")
print(f"\nconflicts (left as-is): {len(conflicts)}")
for s, o, cs in conflicts:
    print(f"   slot{s:2} {o:<12} wanted {cs}")

# sanity: every already-correct key must remain its own code
broke = [i for i in range(N) if ver[i]["match"] and new[i] != old[i]]
if broke:
    print("\nERROR would break correct keys:", [(i, ver[i]["label"]) for i in broke])
    sys.exit(1)

# write corrected keymap (same header/order as calibrate.py export)
binds = " ".join(f"&kp {c}" for c in new)
keymap = ("/* Rebuilt by fix_keymap.py from verify.json. Physical order matches k70core.dts. */\n"
          "#include <behaviors.dtsi>\n#include <dt-bindings/zmk/keys.h>\n"
          "/ { keymap { compatible=\"zmk,keymap\"; default_layer { bindings = <\n"
          f"{binds}\n>; }}; }}; }};\n")
(CAL / "k70core.keymap").write_text(keymap, encoding="utf-8")
print("\nWROTE", CAL / "k70core.keymap")

print("\nStragglers still wrong after this pass (need a targeted recheck):")
for i, lbl, code, got in stragglers:
    tag = "fixed" if (i in fixed_slots or any(code in cs for _, _, cs in [])) else ""
    # a straggler is "resolved" if some slot was set to its code
    resolved = any(c == code for _, _, c in applied)
    print(f"   pos{i:2} {lbl:<7} (was typing '{got}')  {'-> now fixed' if resolved else '-> STILL TODO'}")

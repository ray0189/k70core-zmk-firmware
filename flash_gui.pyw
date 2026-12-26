#!/usr/bin/env python3
"""K70 CORE firmware flasher - graphical, no command line.

Double-click Flash-GUI.bat (or this file) to open it.

Two buttons:
  * Flash custom firmware  -> put our UK ZMK firmware on the keyboard
  * Recover to stock        -> put the original Corsair firmware back

Both verify the image by SHA-256 first and never touch the Corsair bootloader,
so recovery is always possible. Uses the proven flasher7 engine underneath.
"""
import os
import sys
import queue
import threading
import subprocess
from pathlib import Path

import tkinter as tk
from tkinter import ttk, messagebox

HERE = Path(__file__).resolve().parent
FLASHER = HERE / "tools" / "flasher7.py"

CUSTOM = {
    "title": "Custom UK ZMK firmware",
    "image": HERE / "firmware" / "builds" / "final-f6724a5bf79a.bin",
    "sha256": "f6724a5bf79ab6e71a11a6f89a496ceca0301a2c193210f13192d3718a227c30",
    "expect": "ZMK",
    "ok": "Done! The keyboard reboots as 'K70 CORE ZMK' with white lights.",
}
STOCK = {
    "title": "Original Corsair firmware (recovery)",
    "image": HERE / "firmware" / "stock" / "stock.bin",
    "sha256": "b9420c35a4d0a9a056bd688ee71c9bf7525a0eb76c060a8db7f52a1e94eff8ae",
    "expect": "stock",
    "ok": "Done! Back on the original Corsair firmware. You can open iCUE.",
}

# Colours
BG = "#12131a"
CARD = "#1b1d27"
TEXT = "#e8e8ee"
MUTE = "#9aa0b0"
ACCENT = "#4db3ff"
GREEN = "#36d17a"
RED = "#ff5566"
AMBER = "#ffb020"

STEPS = (
    "Before flashing:\n"
    "   1.  Close iCUE and SignalRGB completely.\n"
    "   2.  Unplug the keyboard's USB cable.\n"
    "   3.  Hold the  B  key and the  L  key.\n"
    "   4.  While holding them, plug the USB back in, then release.\n\n"
    "The keyboard is now in loader mode - pick a button below."
)


class App:
    def __init__(self, root):
        self.root = root
        self.q = queue.Queue()
        self.busy = False
        root.title("K70 CORE Firmware Flasher")
        root.configure(bg=BG)
        root.geometry("640x580")
        root.minsize(560, 520)

        wrap = tk.Frame(root, bg=BG)
        wrap.pack(fill="both", expand=True, padx=20, pady=18)

        tk.Label(wrap, text="K70 CORE Firmware Flasher", bg=BG, fg=TEXT,
                 font=("Segoe UI Semibold", 18)).pack(anchor="w")
        tk.Label(wrap, text="Flash the custom firmware, or recover to stock. No typing required.",
                 bg=BG, fg=MUTE, font=("Segoe UI", 10)).pack(anchor="w", pady=(2, 14))

        steps = tk.Frame(wrap, bg=CARD)
        steps.pack(fill="x")
        tk.Label(steps, text=STEPS, bg=CARD, fg=TEXT, font=("Segoe UI", 10),
                 justify="left").pack(anchor="w", padx=14, pady=12)

        btns = tk.Frame(wrap, bg=BG)
        btns.pack(fill="x", pady=16)
        btns.columnconfigure(0, weight=1)
        btns.columnconfigure(1, weight=1)

        self.btn_custom = tk.Button(
            btns, text="\u2b06  Flash custom firmware", command=lambda: self.start(CUSTOM),
            bg=ACCENT, fg="#06121d", activebackground="#6cc3ff", relief="flat",
            font=("Segoe UI Semibold", 12), cursor="hand2", pady=14, bd=0)
        self.btn_custom.grid(row=0, column=0, sticky="ew", padx=(0, 7))

        self.btn_stock = tk.Button(
            btns, text="\u21ba  Recover to stock", command=lambda: self.start(STOCK),
            bg=CARD, fg=TEXT, activebackground="#272a38", relief="flat",
            font=("Segoe UI Semibold", 12), cursor="hand2", pady=14, bd=0)
        self.btn_stock.grid(row=0, column=1, sticky="ew", padx=(7, 0))

        self.status = tk.Label(wrap, text="Ready.", bg=BG, fg=MUTE,
                               font=("Segoe UI", 10), anchor="w")
        self.status.pack(fill="x")
        self.bar = ttk.Progressbar(wrap, mode="indeterminate")

        logframe = tk.Frame(wrap, bg=CARD)
        logframe.pack(fill="both", expand=True, pady=(10, 0))
        self.log = tk.Text(logframe, bg="#0d0e14", fg="#c7ccda", relief="flat",
                           font=("Consolas", 9), wrap="word", height=10, bd=0,
                           padx=10, pady=8, state="disabled")
        sb = tk.Scrollbar(logframe, command=self.log.yview)
        self.log.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.log.pack(side="left", fill="both", expand=True)

        self.check_env()
        self.root.after(80, self.drain)

    # ---- helpers ----
    def write(self, text, tag=None):
        self.log.configure(state="normal")
        self.log.insert("end", text, tag or ())
        self.log.see("end")
        self.log.configure(state="disabled")

    def set_status(self, text, colour=MUTE):
        self.status.configure(text=text, fg=colour)

    def check_env(self):
        if not FLASHER.exists():
            self._disable("Flasher engine missing (tools/flasher7.py).")
            return
        try:
            import hid  # noqa: F401
        except Exception:
            self._disable("Python 'hid' module missing - run via Flash-GUI.bat "
                          "or the system Python (py).")

    def _disable(self, msg):
        self.btn_custom.configure(state="disabled")
        self.btn_stock.configure(state="disabled")
        self.set_status(msg, RED)

    # ---- flashing ----
    def start(self, target):
        if self.busy:
            return
        if not target["image"].exists():
            messagebox.showerror("Missing file", f"Not found:\n{target['image']}")
            return
        warn = ("Recover to the ORIGINAL Corsair firmware?"
                if target is STOCK else "Flash the custom UK ZMK firmware?")
        if not messagebox.askyesno(
                "Confirm",
                f"{warn}\n\nHave you:\n"
                "  - closed iCUE and SignalRGB, and\n"
                "  - done the B + L replug (loader mode)?\n\n"
                "Click Yes to flash now."):
            return
        self.busy = True
        self.btn_custom.configure(state="disabled")
        self.btn_stock.configure(state="disabled")
        self.bar.pack(fill="x", pady=(8, 0))
        self.bar.start(12)
        self.set_status(f"Flashing: {target['title']} ...", AMBER)
        self.log.configure(state="normal"); self.log.delete("1.0", "end")
        self.log.configure(state="disabled")
        self.write(f"Flashing {target['title']}\nImage: {target['image'].name}\n\n")
        threading.Thread(target=self._worker, args=(target,), daemon=True).start()

    def _worker(self, target):
        cmd = [sys.executable, "-P", str(FLASHER), str(target["image"]),
               "--flash-sha256", target["sha256"], "--expect", target["expect"]]
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        try:
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, text=True,
                                    bufsize=1, creationflags=flags)
            for line in proc.stdout:
                self.q.put(("log", line))
            rc = proc.wait()
        except Exception as exc:  # pragma: no cover
            self.q.put(("log", f"\n[error] {exc}\n"))
            rc = -1
        self.q.put(("done", (rc, target)))

    def drain(self):
        try:
            while True:
                kind, payload = self.q.get_nowait()
                if kind == "log":
                    self.write(payload)
                elif kind == "done":
                    self._finish(*payload)
        except queue.Empty:
            pass
        self.root.after(80, self.drain)

    def _finish(self, rc, target):
        self.busy = False
        self.bar.stop(); self.bar.pack_forget()
        self.btn_custom.configure(state="normal")
        self.btn_stock.configure(state="normal")
        if rc == 0:
            self.set_status(target["ok"], GREEN)
            self.write("\n" + target["ok"] + "\n")
        else:
            self.set_status("Flash failed - see the log. Try the B+L replug again.", RED)
            self.write(f"\n[x] Flasher exited with code {rc}. Make sure iCUE/SignalRGB "
                       "are closed and you did the B+L replug, then retry.\n"
                       "Recover to stock restores the original firmware if needed.\n")


def main():
    root = tk.Tk()
    try:
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure("TProgressbar", background=ACCENT, troughcolor=CARD, bordercolor=CARD)
    except Exception:
        pass
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()

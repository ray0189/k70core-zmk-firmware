# Install & use the flasher (easy guide)

A click-by-click guide to flashing the custom firmware — or putting the
original Corsair firmware back — using the simple window app. No commands once
it's set up.

**You need:** a Windows PC, your K70 CORE keyboard, and its USB cable.

---

## One-time setup (about 3 minutes)

### 1. Install Python
- Go to **https://www.python.org/downloads/** and click the big yellow
  **Download Python** button.
- Run the installer. **Important:** on the first screen, tick
  **"Add python.exe to PATH"**, then click **Install Now**.

### 2. Install the USB helper
This is the only time you type a command.
- Press the **Windows key**, type `cmd`, and open **Command Prompt**.
- Type this and press Enter:
  ```
  pip install hidapi
  ```
- Wait for it to say it's done, then close the window.

### 3. Get the files
- On the project's GitHub page, click the green **`< > Code`** button →
  **Download ZIP**.
- **Right-click** the downloaded ZIP → **Extract All** → pick a folder you'll
  remember (e.g. your Desktop).

That's the setup done. You won't need to repeat it.

---

## Flashing (every time)

### 1. Open the app
- Open the extracted folder and **double-click `Flash-GUI.bat`**.
- A dark window titled **"K70 CORE Firmware Flasher"** opens.

### 2. Put the keyboard in loader mode
This is the one physical step the computer can't do for you:
1. Close **iCUE** and **SignalRGB** if they're open.
2. **Unplug** the keyboard's USB cable.
3. **Hold down the `B` key and the `L` key.**
4. While still holding them, **plug the USB back in**, then let go.

### 3. Click a button
- **⬆ Flash custom firmware** — installs the custom UK ZMK firmware.
- **↺ Recover to stock** — puts the original Corsair firmware back.

Confirm the popup. The progress bar runs for ~30 seconds, the log fills in, and
the status line turns **green** when it's done. The keyboard reboots itself.

---

## If something's not right

| What you see | What to do |
|---|---|
| Status says **"hid module missing"** | Re-do setup step 2 (`pip install hidapi`). Make sure you ticked "Add to PATH" when installing Python. |
| Double-clicking the `.bat` flashes a black window and closes | Python isn't installed or wasn't added to PATH — redo setup step 1. |
| **"Timed out waiting for loader"** in the log | The B+L replug didn't take. Unplug, hold B+L, plug back in, and try again. |
| Flash **failed** | Close iCUE and SignalRGB, do the B+L replug again, and retry. If the keyboard acts up, use **Recover to stock** — it restores the original firmware. |

**You can't permanently brick it.** The Corsair loader is never overwritten, so
**Recover to stock** always brings the keyboard back to normal. Corsair's iCUE
can also recover it.

> Prefer the command line? See the "Flash or recover" section in the
> [README](README.md).

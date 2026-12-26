"""Focused Windows test window. No hooks, files or ordinary key recording."""
import tkinter as tk
names=['Media','Dial press','ISO hash','ISO backslash','Right Shift','AltGr','Fn','Menu','Right Ctrl','Left Win','Dial down','Dial up']
root=tk.Tk()
root.title('K70 controls')
tk.Label(root,text='Tap Esc + F11 together to enter or leave Test. Look for a blinking Win Lock light.').pack(padx=20,pady=12)
result=tk.StringVar(value='Waiting for F13 through F24')
tk.Label(root,textvariable=result,font=('Segoe UI',16)).pack(pady=15)
counts=[0]*12
def show(e):
    i=e.keycode-124
    if 0<=i<12:
        counts[i]+=1
        result.set(f'F{i+13}  {names[i]}   x{counts[i]}')
        return 'break'
root.bind('<KeyPress>',show)
root.mainloop()

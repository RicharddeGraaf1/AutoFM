"""Pauzeknop voor Richard: klein venster dat altijd bovenop FM staat (wens 29 okt 2026: 'af en toe overnemen').

Pauze = vlagbestand logs/pauze.flag; de spellus (speel.py) doet niets zolang het bestaat en gaat daarna verder
vanaf het scherm waar FM dan staat. Starten: `pythonw -m autofm.mod.pauze` (speel.py doet dat zelf).
"""
import os
import pathlib
import subprocess
import sys

LOGS = pathlib.Path(__file__).resolve().parents[2] / "logs"
VLAG = LOGS / "pauze.flag"
SLOT = LOGS / "pauze.pid"


def gepauzeerd() -> bool:
    return VLAG.exists()


def zet(aan: bool):
    LOGS.mkdir(exist_ok=True)
    if aan:
        VLAG.write_text("pauze", encoding="utf-8")
    else:
        VLAG.unlink(missing_ok=True)


def _draait() -> bool:
    try:
        pid = int(SLOT.read_text())
    except (OSError, ValueError):
        return False
    r = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True)
    return str(pid) in r.stdout


def start_venster():
    """Venster in een los proces starten (één keer)."""
    if _draait():
        return
    exe = pathlib.Path(sys.executable)
    w = exe.with_name("pythonw.exe")
    subprocess.Popen([str(w if w.exists() else exe), "-m", "autofm.mod.pauze"],
                     cwd=str(LOGS.parent), creationflags=getattr(subprocess, "DETACHED_PROCESS", 0))


def venster():
    import tkinter as tk
    LOGS.mkdir(exist_ok=True)
    SLOT.write_text(str(os.getpid()))
    root = tk.Tk()
    root.title("AutoFM")
    root.attributes("-topmost", True)
    root.resizable(False, False)
    root.geometry(f"+12+{root.winfo_screenheight() - 120}")
    knop = tk.Button(root, width=18, font=("Segoe UI", 11, "bold"))
    uitleg = tk.Label(root, font=("Segoe UI", 8))

    def toon():
        if gepauzeerd():
            knop.config(text="▶  Hervat bot", bg="#2e7d32", fg="white")
            uitleg.config(text="bot staat stil — jij speelt")
        else:
            knop.config(text="⏸  Pauze", bg="#c62828", fg="white")
            uitleg.config(text="bot speelt")

    def wissel():
        zet(not gepauzeerd())
        toon()

    def ververs():
        toon()
        root.attributes("-topmost", True)
        root.after(2000, ververs)

    knop.config(command=wissel)
    knop.pack(padx=6, pady=(6, 0))
    uitleg.pack(pady=(0, 6))
    ververs()
    root.mainloop()


if __name__ == "__main__":
    venster()

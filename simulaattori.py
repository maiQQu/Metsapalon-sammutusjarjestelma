import tkinter as tk
from tkinter import ttk
import math
import time
from dataclasses import dataclass, field
from typing import List, Tuple

#  Värit & fontit

BG     = "#ffffff"
BG2    = "#f5f5f4"
BG3    = "#eeede8"
TEXT1  = "#1a1a18"
TEXT2  = "#5a5a56"
TEXT3  = "#9a9a94"
BORDER = "#cccccc"
BLUE   = "#2980B9"
GREEN  = "#27AE60"
ORANGE = "#E67E22"
RED    = "#C0392B"

FONT_TITLE = ("Helvetica", 14, "bold")
FONT_B     = ("Helvetica", 11, "bold")
FONT_S     = ("Helvetica", 9)
FONT_XS    = ("Helvetica", 8)

#  Simulaattorin tila

@dataclass
class SimState:
    ch: List[float] = field(default_factory=lambda: [0.0] * 6)
    pump_on: bool    = False
    hose_on: bool    = False
    signal_ok: bool  = True
    estop: bool      = False
    pressure: float  = 0.0
    flow: float      = 0.0
    temp: float      = 22.0


STATE = SimState()

#  Joystick-widget

class Joystick(tk.Canvas):
    R     = 48
    THUMB = 11
    LIMIT = 32

    def __init__(self, master, on_change=None, **kw):
        sz = self.R * 2 + 6
        super().__init__(master, width=sz, height=sz,
                         bg=BG2, highlightthickness=1,
                         highlightbackground=BORDER, **kw)
        self.on_change = on_change
        self.cx = self.cy = self.R + 3
        self.tx = self.cx
        self.ty = self.cy
        self.vx = 0.0
        self.vy = 0.0
        self._draw()
        self.bind("<ButtonPress-1>",   self._press)
        self.bind("<B1-Motion>",       self._drag)
        self.bind("<ButtonRelease-1>", self._release)

    def _draw(self):
        self.delete("all")
        c, r = self.cx, self.R
        self.create_oval(c-r, c-r, c+r, c+r, outline=BORDER, width=1, fill=BG2)
        self.create_line(c, c-r+4, c, c+r-4, fill=BORDER, width=1)
        self.create_line(c-r+4, c, c+r-4, c, fill=BORDER, width=1)
        tr = self.THUMB
        self.create_oval(self.tx-tr, self.ty-tr,
                         self.tx+tr, self.ty+tr,
                         fill=BLUE, outline="#1a5f8a", width=1)

    def _clamp(self, v, lo, hi):
        return max(lo, min(hi, v))

    def _press(self, e):
        self._update(e.x, e.y)

    def _drag(self, e):
        self._update(e.x, e.y)

    def _release(self, e):
        self.tx, self.ty = self.cx, self.cy
        self.vx, self.vy = 0.0, 0.0
        self._draw()
        if self.on_change:
            self.on_change(0.0, 0.0)

    def _update(self, mx, my):
        dx = mx - self.cx
        dy = my - self.cy
        dist = math.hypot(dx, dy)
        if dist > self.LIMIT:
            dx = dx / dist * self.LIMIT
            dy = dy / dist * self.LIMIT
        self.tx = self.cx + dx
        self.ty = self.cy + dy
        self.vx =  dx / self.LIMIT
        self.vy = -dy / self.LIMIT   # ylös = positiivinen
        self._draw()
        if self.on_change:
            self.on_change(self.vx, self.vy)

#  Kanavapalkkiwidget

class ChannelBar(tk.Frame):
    BAR_W = 155

    def __init__(self, master, label, **kw):
        super().__init__(master, bg=BG2, **kw)
        tk.Label(self, text=label, width=15, anchor="w",
                 bg=BG2, font=FONT_S, fg=TEXT2).pack(side="left")
        self.canvas = tk.Canvas(self, width=self.BAR_W, height=10,
                                bg=BG3, highlightthickness=0)
        self.canvas.pack(side="left", padx=(0, 6))
        self.val_lbl = tk.Label(self, text="0", width=5, anchor="e",
                                bg=BG2, font=FONT_S, fg=TEXT2)
        self.val_lbl.pack(side="left")

    def set(self, value, boolean=False):
        self.canvas.delete("all")
        w = self.BAR_W
        if boolean:
            color  = GREEN if value else BG3
            fill_w = w if value else 0
            text   = "ON" if value else "OFF"
        else:
            fill_w = int(((value + 100) / 200) * w)
            color  = ORANGE if value < 0 else BLUE
            text   = f"{int(value):+d}" if value != 0 else "0"
        if fill_w > 0:
            self.canvas.create_rectangle(0, 0, fill_w, 10,
                                         fill=color, outline="")
        self.val_lbl.config(text=text)

#  Hydrauliikkakaavio

class HydraulicDiagram(tk.Canvas):
    W, H = 300, 225

    def __init__(self, master, **kw):
        super().__init__(master, width=self.W, height=self.H,
                         bg=BG, highlightthickness=0, **kw)
        self.pump_on = False
        self.v1_pct  = 0.0
        self.v2_pct  = 0.0
        self.draw()

    def update_state(self, pump_on, v1, v2):
        self.pump_on = pump_on
        self.v1_pct  = abs(v1)
        self.v2_pct  = abs(v2)
        self.draw()

    def draw(self):
        self.delete("all")
        c = self

        # CAN-väylä
        c.create_line(50, 30, 285, 30, dash=(5, 3), fill=TEXT3, width=1)
        c.create_text(168, 22, text="CAN-väylä 250kbps", font=FONT_XS, fill=TEXT3)

        # Teensy
        self._box(c, 55, 38, 82, 24, "#d4edda", "#aaa", "Teensy 4.1")
        c.create_line(96, 38, 96, 30, fill=TEXT3, width=1)

        # PVEM
        self._box(c, 158, 38, 50, 18, "#dce8fa", "#aaa", "PVEM")
        c.create_line(183, 56, 183, 30, fill=TEXT3, width=1)

        # Tank
        c.create_rectangle(10, 158, 58, 212, outline="#888", width=1)
        c.create_text(34, 170, text="Tank", font=FONT_XS, fill=TEXT3)
        fill_h = int(22 * (min(STATE.pressure, 80) / 80))
        if fill_h > 0:
            c.create_rectangle(12, 210 - fill_h, 56, 210,
                               fill=BLUE, outline="")

        # Pumppu
        c.create_oval(70, 160, 108, 198, outline="#888", width=1, fill=BG2)
        c.create_text(89, 179, text="Pump", font=FONT_XS, fill=TEXT3)

        # Putki tank → pumppu
        c.create_line(58, 184, 70, 184, fill="#999", width=2,
                      arrow=tk.LAST, arrowshape=(6, 8, 3))

        # Putki pumppu → PVG32
        pipe_color = BLUE if self.pump_on else "#cccccc"
        c.create_line(108, 184, 132, 184, 132, 132,
                      fill=pipe_color, width=2,
                      arrow=tk.LAST, arrowshape=(6, 8, 3))

        # PVG32-lohko
        c.create_rectangle(132, 103, 222, 215, outline="#888", width=1)
        c.create_text(177, 116, text="PVG32", font=FONT_S, fill=TEXT1)

        # Venttiilit
        self._valve(c, 140, 124, 74, 22, self.v1_pct,
                    "V1: Tykki horis.", BLUE)
        self._valve(c, 140, 152, 74, 22, self.v2_pct,
                    "V2: Tykki vert.", BLUE)
        self._valve(c, 140, 180, 74, 22,
                    1.0 if self.pump_on else 0.0,
                    "V3: Pumppu", GREEN)

        # Toimilaitesylinteri
        c.create_rectangle(238, 88, 290, 158, outline="#888", width=1)
        c.create_text(264, 106, text="Tykki", font=FONT_XS, fill=TEXT3)
        act_h = int(32 * max(self.v1_pct, self.v2_pct))
        if act_h > 0:
            c.create_rectangle(240, 120, 288, 120 + act_h,
                               fill=BLUE, outline="")

        # Putki PVG32 → sylinteri
        c.create_line(222, 144, 238, 130,
                      fill=pipe_color, width=2,
                      arrow=tk.LAST, arrowshape=(6, 8, 3))

    @staticmethod
    def _box(c, x, y, w, h, fill, outline, text):
        c.create_rectangle(x, y, x+w, y+h, fill=fill, outline=outline)
        c.create_text(x + w//2, y + h//2, text=text, font=FONT_XS, fill="#333")

    @staticmethod
    def _valve(c, x, y, w, h, pct, label, color):
        c.create_rectangle(x, y, x+w, y+h, fill="#e0e0da", outline="#bbb")
        if pct > 0:
            c.create_rectangle(x+1, y+1, x+1+int((w-2)*pct), y+h-1,
                               fill=color, outline="")
        c.create_text(x + w//2, y + h//2, text=label,
                      font=FONT_XS, fill="#555")


#  Pääikkuna

class App(tk.Tk):
    TICK_MS = 50

    def __init__(self):
        super().__init__()
        self.title("Metsäpalo-sammutusajoneuvon simulaattori")
        self.resizable(False, False)
        self.configure(bg=BG)
        self._sim_tick = 0
        self._build_ui()
        self._init_status()
        self._schedule()

    # UI-rakenne

    def _build_ui(self):
        pad = dict(padx=8, pady=5)

        # Fail-safe -banneri (piilotettu alussa)
        self.fs_banner = tk.Label(
            self, text="", bg=RED, fg="white",
            font=FONT_B, pady=5)

        # Otsikkorivi
        top = tk.Frame(self, bg=BG)
        top.pack(fill="x", **pad)
        tk.Label(top, text="Metsäpalo-sammutusajoneuvon simulaattori",
                 font=FONT_TITLE, bg=BG, fg=TEXT1).pack(side="left")
        self.estop_btn = tk.Button(
            top, text="  HÄTÄ-STOP  ",
            bg=RED, fg="white", font=FONT_B,
            relief="flat", pady=5,
            command=self._trigger_estop)
        self.estop_btn.pack(side="right")

        # Yhteyspalkki
        conn = tk.Frame(self, bg=BG)
        conn.pack(fill="x", padx=8, pady=(0, 4))
        self.signal_dot = tk.Label(conn, text="●", fg=GREEN, bg=BG,
                                   font=("Helvetica", 11))
        self.signal_dot.pack(side="left")
        self.signal_lbl = tk.Label(
            conn, text="Jeti Duplex REX3 – yhteys OK",
            bg=BG, font=FONT_S, fg=TEXT2)
        self.signal_lbl.pack(side="left", padx=4)
        self.rssi_lbl = tk.Label(conn, text="RSSI: 98%",
                                 bg=BG, font=FONT_S, fg=TEXT3)
        self.rssi_lbl.pack(side="right")

        # 2×2-ruudukko
        grid = tk.Frame(self, bg=BG)
        grid.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self._build_rc_panel(grid)
        self._build_hyd_panel(grid)
        self._build_can_panel(grid)
        self._build_status_panel(grid)

    def _card(self, parent, title, row, col):
        f = tk.LabelFrame(parent, text=title, bg=BG2,
                          font=FONT_XS, fg=TEXT2,
                          relief="groove", bd=1,
                          padx=8, pady=6)
        f.grid(row=row, column=col, padx=5, pady=5, sticky="nsew")
        parent.rowconfigure(row, weight=1)
        parent.columnconfigure(col, weight=1)
        return f

    # RC-paneeli

    def _build_rc_panel(self, parent):
        f = self._card(parent, "RC-kanavat  (Jeti Duplex DS-14)", 0, 0)

        self.ch_bars: List[ChannelBar] = []
        for lbl in ["CH1  Ajo", "CH2  Ohjaus",
                    "CH3  Tykki horis.", "CH4  Tykki vert.",
                    "CH5  Pumppu", "CH6  Letku"]:
            bar = ChannelBar(f, lbl)
            bar.pack(anchor="w", pady=1)
            self.ch_bars.append(bar)

        js_row = tk.Frame(f, bg=BG2)
        js_row.pack(pady=(8, 4))
        for side, label, cb in [
            ("left",  "Ajo / Ohjaus  (CH1+2)", self._js_left_cb),
            ("left",  "Tykki  (CH3+4)",        self._js_right_cb),
        ]:
            col = tk.Frame(js_row, bg=BG2)
            col.pack(side=side, padx=12)
            js = Joystick(col, on_change=cb)
            js.pack()
            tk.Label(col, text=label, bg=BG2,
                     font=FONT_XS, fg=TEXT3).pack()
            if cb == self._js_left_cb:
                self._js_left_widget = js
            else:
                self._js_right_widget = js

        btn_row = tk.Frame(f, bg=BG2)
        btn_row.pack(pady=(4, 0))

        self.pump_btn = tk.Button(
            btn_row, text="Pumppu (CH5)",
            font=FONT_S, relief="flat", bd=1,
            bg=BG3, fg=TEXT1, padx=8, pady=3,
            command=lambda: self._toggle("pump"))
        self.pump_btn.pack(side="left", padx=3)

        self.hose_btn = tk.Button(
            btn_row, text="Letku (CH6)",
            font=FONT_S, relief="flat", bd=1,
            bg=BG3, fg=TEXT1, padx=8, pady=3,
            command=lambda: self._toggle("hose"))
        self.hose_btn.pack(side="left", padx=3)

        self.sig_btn = tk.Button(
            btn_row, text="Katkaise yhteys",
            font=FONT_S, relief="flat", bd=1,
            bg=ORANGE, fg="white", padx=8, pady=3,
            command=self._toggle_signal)
        self.sig_btn.pack(side="left", padx=3)

    # Hydrauliikkapaneeli 

    def _build_hyd_panel(self, parent):
        f = self._card(parent, "Hydrauliikka  – Danfoss PVG32 / PVEM", 0, 1)
        self.hyd = HydraulicDiagram(f)
        self.hyd.pack()
        met = tk.Frame(f, bg=BG2)
        met.pack(fill="x", pady=(6, 0))
        self.m_pressure = self._metric(met, "Paine",     "0 bar")
        self.m_flow     = self._metric(met, "Virtaus",   "0 l/min")
        self.m_temp     = self._metric(met, "Lämpötila", "22 °C")

    @staticmethod
    def _metric(parent, label, value):
        box = tk.Frame(parent, bg=BG3, padx=8, pady=5)
        box.pack(side="left", expand=True, fill="x", padx=3)
        tk.Label(box, text=label, bg=BG3,
                 font=FONT_XS, fg=TEXT3).pack()
        lbl = tk.Label(box, text=value, bg=BG3,
                       font=("Helvetica", 15, "bold"), fg=TEXT1)
        lbl.pack()
        return lbl

    # CAN-loki

    def _build_can_panel(self, parent):
        f = self._card(parent, "CAN-väylä  – viestiloki", 1, 0)
        self.can_text = tk.Text(
            f, height=10, width=46,
            bg=BG3, fg=TEXT2,
            font=("Courier New", 10),
            relief="flat", state="disabled", wrap="none")
        sb = ttk.Scrollbar(f, command=self.can_text.yview)
        self.can_text.configure(yscrollcommand=sb.set)
        self.can_text.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

    # Tilapaneeli

    def _build_status_panel(self, parent):
        f = self._card(parent, "Järjestelmän tila", 1, 1)
        self.status_text = tk.Text(
            f, height=10, width=36,
            bg=BG3, fg=TEXT2,
            font=("Helvetica", 10),
            relief="flat", state="disabled")
        self.status_text.tag_config("ok",   foreground=GREEN)
        self.status_text.tag_config("warn", foreground=ORANGE)
        self.status_text.tag_config("err",  foreground=RED)
        sb2 = ttk.Scrollbar(f, command=self.status_text.yview)
        self.status_text.configure(yscrollcommand=sb2.set)
        self.status_text.pack(side="left", fill="both", expand=True)
        sb2.pack(side="right", fill="y")

    # Alkutila

    def _init_status(self):
        for msg, lvl in [
            ("Järjestelmä käynnistetty", "ok"),
            ("Jeti Duplex REX3 yhdistetty", "ok"),
            ("Teensy 4.1 online", "ok"),
            ("CAN-väylä 250kbps OK", "ok"),
            ("PVEM×3 vastaavat", "ok"),
            ("Pumppu: OFF", "warn"),
        ]:
            self._add_status(msg, lvl)

    # Joystick-callbackit

    def _js_left_cb(self, vx, vy):
        STATE.ch[0] = round(vy * 100)
        STATE.ch[1] = round(vx * 100)

    def _js_right_cb(self, vx, vy):
        STATE.ch[2] = round(vx * 100)
        STATE.ch[3] = round(vy * 100)

    # Napit

    def _toggle(self, which):
        if STATE.estop:
            return
        if which == "pump":
            STATE.pump_on = not STATE.pump_on
            self.pump_btn.config(
                bg=GREEN if STATE.pump_on else BG3,
                fg="white" if STATE.pump_on else TEXT1)
            self._add_status(
                "Pumppu käynnistetty" if STATE.pump_on else "Pumppu pysäytetty",
                "ok" if STATE.pump_on else "warn")
        elif which == "hose":
            STATE.hose_on = not STATE.hose_on
            self.hose_btn.config(
                bg=GREEN if STATE.hose_on else BG3,
                fg="white" if STATE.hose_on else TEXT1)
            self._add_status(
                "Letku avattu" if STATE.hose_on else "Letku suljettu",
                "ok" if STATE.hose_on else "warn")

    def _toggle_signal(self):
        if STATE.estop:
            return
        STATE.signal_ok = not STATE.signal_ok
        if not STATE.signal_ok:
            self.signal_dot.config(fg=RED)
            self.signal_lbl.config(text="Jeti Duplex – YHTEYS KATKAISTU")
            self.sig_btn.config(text="Palauta yhteys", bg=BG3, fg=TEXT1)
            self.fs_banner.config(text="⚠  FAIL-SAFE AKTIVOITU – yhteys katkaistu")
            self.fs_banner.pack(fill="x", padx=8, pady=(0, 4), before=self.winfo_children()[1])
            STATE.pump_on = False
            STATE.hose_on = False
            self.pump_btn.config(bg=BG3, fg=TEXT1)
            self.hose_btn.config(bg=BG3, fg=TEXT1)
            self._add_status("RC-yhteys katkaistu – fail-safe aktivoitu", "err")
        else:
            self.signal_dot.config(fg=GREEN)
            self.signal_lbl.config(text="Jeti Duplex REX3 – yhteys OK")
            self.sig_btn.config(text="Katkaise yhteys", bg=ORANGE, fg="white")
            self.fs_banner.pack_forget()
            self._add_status("RC-yhteys palautettu", "ok")

    def _trigger_estop(self):
        STATE.estop     = True
        STATE.pump_on   = False
        STATE.hose_on   = False
        STATE.signal_ok = False
        self.signal_dot.config(fg=RED)
        self.signal_lbl.config(text="HÄTÄ-STOP AKTIVOITU")
        self.fs_banner.config(
            text="🚨  HÄTÄ-STOP – Kaikki toimilaitteet pysäytetty")
        self.fs_banner.pack(fill="x", padx=8, pady=(0, 4),
                            before=self.winfo_children()[1])
        self.pump_btn.config(bg=BG3, fg=TEXT1)
        self.hose_btn.config(bg=BG3, fg=TEXT1)
        self._add_status("HÄTÄ-STOP aktivoitu – kaikki pysäytetty", "err")
        self._add_can("0x1FF", "ESTOP", "FF FF FF FF")

    # Simulointisilmukka

    def _schedule(self):
        self._tick()
        self.after(self.TICK_MS, self._schedule)

    def _tick(self):
        self._sim_tick += 1
        s = STATE

        if s.estop:
            self._update_channels(0, 0, 0, 0, False, False)
            self._update_hydraulics()
            return

        sig  = s.signal_ok
        ch1  = s.ch[0] if sig else 0.0
        ch2  = s.ch[1] if sig else 0.0
        ch3  = s.ch[2] if sig else 0.0
        ch4  = s.ch[3] if sig else 0.0
        pump = sig and s.pump_on
        hose = sig and s.hose_on

        self._update_channels(ch1, ch2, ch3, ch4, pump, hose)

        # Hydrauliikan fysiikka
        target_p = (40 + abs(ch1) * 0.4 + (20 if hose else 0)) if pump else 0.0
        s.pressure += (target_p - s.pressure) * 0.12
        target_f = ((30 + abs(ch1) * 0.2) if hose else (5 + abs(ch1) * 0.1)) if pump else 0.0
        s.flow    += (target_f - s.flow) * 0.10
        s.temp     = min(65.0, s.temp + 0.025) if pump else max(22.0, s.temp - 0.012)
        self._update_hydraulics()

        # CAN-viestit
        t = self._sim_tick
        if t % 8 == 0 and (ch1 != 0 or ch2 != 0):
            b1 = f"{int((ch1 + 100) / 2):02X}"
            b2 = f"{int((ch2 + 100) / 2):02X}"
            self._add_can("0x201", "PVEM_DRIVE", f"{b1} {b2} 00 00")
        if t % 12 == 0 and (ch3 != 0 or ch4 != 0):
            b3 = f"{int((ch3 + 100) / 2):02X}"
            b4 = f"{int((ch4 + 100) / 2):02X}"
            self._add_can("0x202", "PVEM_TYKKI", f"{b3} {b4} 00 00")
        if t % 20 == 0 and pump:
            payload = "01 01 00 00" if hose else "01 00 00 00"
            self._add_can("0x203", "PVEM_PUMP", payload)
            tp = f"{int(s.pressure):02X}"
            tf = f"{int(s.flow):02X}"
            tt = f"{int(s.temp):02X}"
            self._add_can("0x300", "TELEMETRY", f"P:{tp} F:{tf} T:{tt} 00")

        # RSSI
        rssi = int(92 + math.sin(time.time() / 3) * 6) if sig else 0
        self.rssi_lbl.config(text=f"RSSI: {rssi}%" if sig else "RSSI: —")

    # DOM-päivitykset 

    def _update_channels(self, c1, c2, c3, c4, pump, hose):
        for i, v in enumerate([c1, c2, c3, c4]):
            self.ch_bars[i].set(v, boolean=False)
        self.ch_bars[4].set(pump, boolean=True)
        self.ch_bars[5].set(hose, boolean=True)

    def _update_hydraulics(self):
        s = STATE
        self.m_pressure.config(text=f"{s.pressure:.0f} bar")
        self.m_flow.config(    text=f"{s.flow:.0f} l/min")
        self.m_temp.config(    text=f"{s.temp:.0f} °C")
        v1 = abs(STATE.ch[2]) / 100
        v2 = abs(STATE.ch[3]) / 100
        self.hyd.update_state(STATE.pump_on, v1, v2)

    # Loki-apufunktiot

    def _add_can(self, msg_id: str, name: str, data: str):
        t    = time.strftime("%H:%M:%S")
        line = f"{t}  {msg_id}  [{name}]  {data}\n"
        w    = self.can_text
        w.config(state="normal")
        w.insert("1.0", line)
        if int(w.index("end-1c").split(".")[0]) > 200:
            w.delete("150.0", "end")
        w.config(state="disabled")

    def _add_status(self, msg: str, level: str = "ok"):
        prefix = {"ok": "✓ ", "warn": "⚠ ", "err": "✕ "}.get(level, "  ")
        t      = time.strftime("%H:%M:%S")
        line   = f"{t}  {prefix}{msg}\n"
        w      = self.status_text
        w.config(state="normal")
        w.insert("1.0", line, level)
        if int(w.index("end-1c").split(".")[0]) > 100:
            w.delete("80.0", "end")
        w.config(state="disabled")


#  Käynnistys

if __name__ == "__main__":
    app = App()
    app.mainloop()
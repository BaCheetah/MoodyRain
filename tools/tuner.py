"""MoodyRain Tuner: sliders for the dev tuning values + one-click dev build (never released).

  python -I tools/tuner.py [--game "<KCD2>"] [--modtools "<KCD2Mod>"]

Edits the loose <game>/Engine/Shaders/HWScripts/CryFX/MoodyRainTuning.cfi and runs tools/build_dev.py, which compiles
the values into the dev pak and installs it. Close the game before building (the pak is locked while it runs).
"""
import argparse
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import messagebox, ttk

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402
import build_dev  # noqa: E402

DEFAULT_GAME = r'E:\SteamLibrary\steamapps\common\KingdomComeDeliverance2'
DEFAULT_MODTOOLS = r'E:\SteamLibrary\steamapps\common\KCD2Mod'
BUILD_DEV = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build_dev.py')
BUILD = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build.py')
GAME_EXE = 'KingdomCome.exe'

# slider ranges (min, max); values typed into the box may go beyond, the slider then widens
RANGES = {
    'MR_DAY_LOG2_NIGHT': (-16, -6), 'MR_DAY_LOG2_DAY': (-12, -2),
    'MR_FADE_INTENSITY': (0.05, 2), 'MR_HEAVY_DRIZZLE': (0.05, 2), 'MR_HEAVY_RAIN': (0.2, 4), 'MR_HEAVY_DOWNPOUR': (2, 16),
    **{'MR_%s_%s' % (k, w): (0, 2) for k in ('DENS', 'SIZE', 'LEN', 'ALPHA') for w in ('DRIZZLE', 'RAIN', 'DOWNPOUR')},
    'MR_CORE_BRIGHT': (0, 2), 'MR_RIM_BRIGHT': (0, 2), 'MR_LIT_BASE': (0, 6), 'MR_FLAT_VANILLA_LIFT': (0, 2),
    'MR_ALPHA_MASTER': (0, 2), 'MR_DROP_STRENGTH': (0, 6), 'MR_LONG_P': (0, 0.1), 'MR_FLY_P': (0, 0.5),
    'MR_LIT_MIX': (0, 1), 'MR_LIT_THRESHOLD': (0, 5), 'MR_LIT_RANGE': (0.5, 10), 'MR_LIT_GAIN': (0, 8),
    'MR_LIT_SKY_DIM': (0, 1), 'MR_LIT_AMB_NIGHT': (0, 3), 'MR_LIT_AMB_DAY': (0, 3),
    'MR_LIT_ALPHA_NIGHT': (0, 1), 'MR_LIT_ALPHA_DAY': (0, 1), 'MR_LIT_ALPHA_MAX': (0, 1),
    'MR_FLAT_CONST': (0, 0.01), 'MR_FLAT_LIGHT_NIGHT': (0, 4), 'MR_FLAT_LIGHT_DAY': (0, 4),
    'MR_FLAT_LUM_NIGHT': (0, 3), 'MR_FLAT_LUM_DAY': (0, 3), 'MR_FLAT_ALPHA_NIGHT': (0, 3),
    'MR_FLAT_ALPHA_DAY': (0, 3), 'MR_BRIGHT_MASTER': (0, 3), 'MR_DEBUG_VIEW': (0, 1), 'MR_LIT_SKYLIGHT': (0, 2), 'MR_SKY_GROUND_RATIO': (0.005, 0.3),
    'MR_ATTEN_LEVEL': (0, 1.5), 'MR_TOP_FADE': (0.02, 1), 'MR_OCC_ERODE': (0, 4),
}

# hover help (German, for the tuning user): what the value does and which way it pushes the look
_N, _T = 'nachts', 'tagsüber'
HELP = {
    'MR_DAY_LOG2_NIGHT': 'Wo „Nacht“ endet: log2 der mittleren Szenenhelligkeit, bis zu der volle Nachtwerte gelten.\n'
                         'Gemessen im Regen: Nacht ≈ −12,3 · Dämmerung/Wald −11,8 … −9,4 · Regentag −7,8 … −6,5.\n'
                         '↑ höher: auch hellere Szenen (Dämmerung, Wald) bekommen noch den Nacht-Look.',
    'MR_DAY_LOG2_DAY': 'Wo „Tag“ beginnt: ab dieser Helligkeit gelten volle Tageswerte, dazwischen wird übergeblendet.\n'
                       '↓ niedriger: der Tag-Look setzt schon in der Dämmerung ein.\n'
                       '↑ höher: auch ein Regentag bleibt teilweise beim Nacht-Look.',
    'MR_FADE_INTENSITY': 'Ausklingen: unter dieser Regenstärke (Engine-Faktor) dünnt der Regen aus und blendet weg.\n'
                         '↑ höher: der Regen verschwindet früher (vor dem Regengeräusch).\n'
                         '↓ niedriger: der Regen bleibt bis kurz vor Schluss voll und hört dann abrupter auf.',
    'MR_HEAVY_DRIZZLE': 'Regenstärke, die als „Niesel“ gilt. Darunter gelten die *_DRIZZLE-Werte voll.\n'
                        'Wert = 8 × Regenintensität. Gezeichnet ab ≈ 0,16 · MoodyWeather-Niesel 0,12–0,24 ·\n'
                        'leichter Regen ≈ 0,8 · Regen 4–5,7 · Wolkenbruch ≈ 8.\n'
                        '↑ höher: auch leichter Regen sieht nach Niesel aus.',
    'MR_HEAVY_RAIN': 'Mittlerer Ankerpunkt: Regenstärke für „leichten Regen“ (*_RAIN-Werte). Zwischen den drei Ankern\n'
                     'wird logarithmisch übergeblendet, so lässt sich das obere Ende ändern, ohne Niesel zu verschieben.\n'
                     'Standard 0,8 (= Intensität 0,1).',
    'MR_HEAVY_DOWNPOUR': 'Regenstärke, ab der volle Wolkenbruch-Werte (*_DOWNPOUR) gelten. Dazwischen logarithmisch.\n'
                         '↓ niedriger: normaler Regen (4–5) wirkt schon wie ein Wolkenbruch.',
    'MR_DENS_DRIZZLE': 'Tropfendichte bei Niesel (1 = Grunddichte, etwa jede dritte Zelle ein Tropfen).\n'
                       'Zwischen den Ankern wächst die Dichte geometrisch (gleicher Faktor je Verdopplung der Regenstärke).\n'
                       '↑ mehr Tropfen · ↓ spärlicher. Ab ≈ 3 voll (jede Zelle belegt).',
    'MR_DENS_RAIN': 'Tropfendichte bei leichtem Regen (Anker MR_HEAVY_RAIN).\n↑ mehr Tropfen · ↓ spärlicher.',
    'MR_DENS_DOWNPOUR': 'Tropfendichte beim Wolkenbruch (1 = Grunddichte).\n↑ mehr Tropfen · ↓ spärlicher.',
    'MR_SIZE_RAIN': 'Tropfengröße bei leichtem Regen.\n↑ mehr dicke, helle Tropfen · ↓ feiner.',
    'MR_LEN_RAIN': 'Streifenlänge bei leichtem Regen.\n↑ lange Fäden · ↓ kurze Striche.',
    'MR_ALPHA_RAIN': 'Deckkraft-Faktor bei leichtem Regen.\n↑ sichtbarer · ↓ durchsichtiger.',
    'MR_SIZE_DRIZZLE': 'Tropfengröße bei Niesel: skaliert Breite, Länge und Helligkeit der Einzeltropfen.\n'
                       '↓ feiner, zarter Niesel · ↑ mehr große Tropfen (pro Tropfen gedeckelt).',
    'MR_SIZE_DOWNPOUR': 'Tropfengröße beim Wolkenbruch.\n↑ mehr dicke, helle Tropfen · ↓ feiner.',
    'MR_LEN_DRIZZLE': 'Streifenlänge (Bewegungsunschärfe) bei Niesel. Niesel fällt langsamer → kürzer.\n'
                      '↑ längere Fäden · ↓ eher Punkte.',
    'MR_LEN_DOWNPOUR': 'Streifenlänge beim Wolkenbruch.\n↑ lange Fäden · ↓ kurze Striche.',
    'MR_ALPHA_DRIZZLE': 'Deckkraft-Faktor bei Niesel (wirkt zusätzlich zu den Look-Werten).\n↑ sichtbarer · ↓ durchsichtiger.',
    'MR_ALPHA_DOWNPOUR': 'Deckkraft-Faktor beim Wolkenbruch.\n↑ sichtbarer · ↓ durchsichtiger.',
    'MR_DROP_STRENGTH': 'Grundstärke (Deckung) der normalen Tropfen, noch vor allen anderen Faktoren.\n'
                        'Wirkt wie „Alpha master“, aber nicht auf die Vorbeiflug-Tropfen.\n'
                        '↑ kräftigere Tropfen (sehr hohe Werte machen sie hart und voll deckend).',
    'MR_ATTEN_LEVEL': 'Deckkraft der Tropfen über die Höhe der Regenzylinder, unabhängig vom Blickwinkel.\n'
                      'Vanilla blendete linear (unten 1, Augenhöhe 0,5, oben 0) → nach oben schauen ließ Tropfen verschwinden.\n'
                      '↑ kräftiger in jedem Winkel · ↓ durchsichtiger.',
    'MR_TOP_FADE': 'Anteil der Zylinderhöhe, über den die Tropfen zum oberen Rand hin ausblenden.\n'
                   '↓ klein: auch steil nach oben voller Regen, der Rand kann hart sichtbar werden.\n'
                   '↑ 1 = alter Vanilla-Verlauf (nach oben immer dünner).',
    'MR_OCC_ERODE': 'Regen-Verdeckung (Dächer, Wände): schrumpft den „freien“ Bereich der grob aufgelösten\n'
                    'Verdeckungskarte um so viele ihrer Texel. Gegen Regen, der in Häusern um Fenster/Türen auf die Wand läuft.\n'
                    '0 = Vanilla · ↑ weniger Überstand, aber Regen endet etwas vor Fenster- und Dachkanten.',
    'MR_LONG_P': 'Anteil seltener langer Glanzstreifen (3–5× länger, etwas heller). 0,015 = 1,5 % der Tropfen.\n'
                 'Nur tagsüber, beim Wolkenbruch voll, bei Niesel 30 %. 0 = keine.',
    'MR_FLY_P': 'Vorbeiflug-Tropfen beim Rennen/Galopp (strömen aus der Fahrtrichtung auf die Kamera zu).\n'
                '↑ mehr · 0 = aus. Wirkt erst ab Trab-Geschwindigkeit.',
    'MR_CORE_BRIGHT': 'Helligkeit der Tropfenmitte (Linsen-Effekt: Licht von oben im Kern).\n'
                      '↑ hellerer, glänzender Kern · 1 = flach.',
    'MR_RIM_BRIGHT': 'Helligkeit des Tropfenrands.\n↓ dunklerer Rand → mehr Kontur und Plastizität · 1 = flach.',
    'MR_LIT_MIX': 'Mischung der beiden Looks.\n'
                  '0 = „flach“: Regen überall gleichmäßig sichtbar (war zu penetrant).\n'
                  '1 = „lichtgesteuert“: Regen nur sichtbar, wo Licht ist (war fast unsichtbar).\n'
                  'Die FLAT_*-Werte gelten für 0, die LIT_*-Werte für 1.',
    'MR_LIT_THRESHOLD': 'Lichtgesteuert: ab welcher Helligkeit (relativ zum Bilddurchschnitt) ein Tropfen als „beleuchtet“ gilt.\n'
                        '1 = so hell wie der Durchschnitt, 2 = doppelt so hell (Feuer, Laterne, Blitz, heller Himmel).\n'
                        '↓ niedriger: mehr Regen wird hervorgehoben · ↑ nur noch an echten Lichtquellen.\n'
                        'Mit MR_DEBUG_VIEW 1 zeigt die erste Zahl oben links diesen Wert für das Fadenkreuz.',
    'MR_LIT_RANGE': 'Lichtgesteuert: wie viel heller als die Schwelle es sein muss, bis ein Tropfen voll beleuchtet ist.\n'
                    '↓ kleiner: harter Übergang, wenig Licht genügt · ↑ größer: weicher, langsamer Anstieg.',
    'MR_LIT_GAIN': 'Lichtgesteuert: zusätzliche Helligkeit beleuchteter Tropfen (× lokales Licht).\n'
                   '↑ Tropfen am Feuer, an Laternen und bei Blitzen leuchten stärker auf.',
    'MR_LIT_BASE': 'Lichtgesteuert: Grundhelligkeit jedes Tropfens = lokales Licht × dieser Wert, gemessen in Einheiten '
                   'der Bildhelligkeit (wie der flache Look, der sichtbar war).\n'
                   '↑ hellere Tropfen überall (dunkle Ecken bleiben dunkel) · ↓ dunklere, gräuliche Tropfen.',
    'MR_LIT_SKY_DIM': 'Lichtgesteuert: wie stark Tropfen vor dem Himmel nicht als „beleuchtet“ zählen '
                      '(der helle bedeckte Himmel ist Hintergrund, keine Lichtquelle).\n'
                      '0 = Himmel zählt als Licht (helle Fäden vor dem Himmel) · 1 = vor dem Himmel nie hervorgehoben.',
    'MR_LIT_AMB_NIGHT': 'Lichtgesteuert, %s: Grundaufhellung aus der mittleren Szenenhelligkeit.\n'
                        '↑ der Regen wird auch ohne Licht etwas sichtbar.' % _N,
    'MR_LIT_AMB_DAY': 'Lichtgesteuert, %s: Grundaufhellung aus der mittleren Szenenhelligkeit.\n'
                      '↑ der Regen wird auch ohne Licht etwas sichtbar.' % _T,
    'MR_LIT_ALPHA_NIGHT': 'Lichtgesteuert, %s: Deckkraft unbeleuchteter Tropfen.\n↑ mehr Regen im Dunkeln.' % _N,
    'MR_LIT_ALPHA_DAY': 'Lichtgesteuert, %s: Deckkraft unbeleuchteter Tropfen.\n↑ mehr Regen bei Tag.' % _T,
    'MR_LIT_ALPHA_MAX': 'Lichtgesteuert: Deckkraft voll beleuchteter Tropfen (am Feuer, bei Blitzen).\n'
                        '↑ der Regen im Lichtkegel wird kräftiger.',
    'MR_LIT_SKYLIGHT': 'Lichtgesteuert: Helligkeit der Tropfen durch das Himmelslicht (Anteil der geschätzten '
                       'Himmelshelligkeit). Das ist der Look, den du beim Blick nach oben auf die Bäume unten '
                       'gesehen hast, jetzt unabhängig von der Blickrichtung.\n'
                       '↑ hellere, silbrige Tropfen vor dunklen Objekten · ↓ dezenter. Vor dem Himmel selbst wirken sie kaum.',
    'MR_SKY_GROUND_RATIO': 'Schätzung der Himmelshelligkeit: wie hell der Boden/die Objekte im Verhältnis zum Himmel sind.\n'
                           'Richtig eingestellt bleibt die zweite grüne Zahl der Messanzeige beim Hoch- und '
                           'Geradeausschauen etwa gleich.\n'
                           '↓ kleiner: Tropfen werden beim Geradeausschauen heller (gegenüber Blick nach oben) · '
                           '↑ größer: dunkler.',
    'MR_FLAT_VANILLA_LIFT': 'Flach: Vanilla-Aufhellung = Regenstärke × mittlere Helligkeit.\n'
                            'Im Wolkenbruch bis 8× → grauer, penetranter Schleier. 0 = aus, 1 = Vanilla.',
    'MR_FLAT_CONST': 'Flach: konstante Vanilla-Aufhellung, damit man den Regen nachts sieht.\n'
                     'Nachts sehr stark (0,002 ≈ 10× Nachthelligkeit), tagsüber kaum spürbar.\n'
                     '↓ dunklerer Nachtregen · 0 = nachts fast unsichtbar.',
    'MR_FLAT_LIGHT_NIGHT': 'Flach, %s: wie stark das Umgebungslicht zusätzlich auf die Tropfen kommt.\n'
                           '↑ hellere Tropfen, vor allem an Lichtquellen.' % _N,
    'MR_FLAT_LIGHT_DAY': 'Flach, %s: wie stark das Umgebungslicht zusätzlich auf die Tropfen kommt.\n'
                         '↑ hellere, weißere Tropfen (vor dem Himmel schnell grell).' % _T,
    'MR_FLAT_LUM_NIGHT': 'Flach, %s: Aufhellung aus der mittleren Szenenhelligkeit (überall gleich).\n'
                         '↑ gleichmäßig grauer Regen.' % _N,
    'MR_FLAT_LUM_DAY': 'Flach, %s: Aufhellung aus der mittleren Szenenhelligkeit (überall gleich).\n'
                       '↑ gleichmäßig grauer Regen.' % _T,
    'MR_FLAT_ALPHA_NIGHT': 'Flach, %s: Deckkraft der Tropfen.\n↑ sichtbarer · ↓ durchsichtiger.' % _N,
    'MR_FLAT_ALPHA_DAY': 'Flach, %s: Deckkraft der Tropfen.\n↑ sichtbarer (war bei 1,2 sehr penetrant).' % _T,
    'MR_ALPHA_MASTER': 'Gesamt-Deckkraft, wirkt auf alles. 0 = kein Regen, 1 = wie eingestellt.\n'
                       'Gut für den schnellen Vergleich „mehr oder weniger Regen“.',
    'MR_DEBUG_VIEW': 'Messanzeige: 1 = Fadenkreuz in der Bildmitte und zwei Zahlenzeilen oben links (0 = aus).\n'
                     'Zeile 1 (grün): Himmelsanteil im Bild (0–1) · geschätzte Himmelshelligkeit ×1000 '
                     '(sollte beim Hoch- und Geradeausschauen ähnlich bleiben) · Licht am Kreuz relativ zum '
                     'Bilddurchschnitt · Tag (0–1).\n'
                     'Zeile 2: Bloom/avgLum am Kreuz · Bloom-Durchschnitt/avgLum · avgLum×1000 · Regenstärke.',
    'MR_BRIGHT_MASTER': 'Gesamt-Helligkeit der Tropfen, wirkt auf alles.\n'
                        '↓ dunklere, dezentere Tropfen · ↑ hellere. Ändert die Deckkraft nicht.',
}

# soft rainy palette
BG, CARD, CARD2, INK, MUTED = '#eef3fb', '#ffffff', '#f6f9fe', '#2d3a55', '#8592ad'
ACCENT, ACCENT_DARK, CHANGED, OK, WARN = '#6c9eff', '#4d7fe0', '#fff4d6', '#3fb68b', '#ef7d7d'
FONT = 'Segoe UI'


def parse_value(token):
    return float(token.strip('()').rstrip('fF'))


def format_value(v):
    s = ('%.5f' % v).rstrip('0')
    s = s + '0' if s.endswith('.') else s
    s += 'f'
    return '(%s)' % s if v < 0 else s


def parse_cfi(text):
    """-> list of ('section', text) / ('define', name, value) in file order."""
    items = []
    for line in text.replace('\r\n', '\n').split('\n')[2:]:   # first two lines: file header
        s = line.strip()
        m = build_dev.DEFINE.match(s)
        if m:
            items.append(('define', m.group(2), parse_value(m.group(3))))
        elif s.startswith('//'):
            items.append(('section', s.lstrip('/ ').strip()))
    return items


def write_values(text, values):
    nl = '\r\n' if '\r\n' in text else '\n'
    out = []
    for line in text.replace('\r\n', '\n').split('\n'):
        m = build_dev.DEFINE.match(line.strip())
        if m and m.group(2) in values:
            line = m.group(1) + format_value(values[m.group(2)]) + m.group(4)
        out.append(line)
    return nl.join(out)


def pretty(name):
    return name[3:].replace('_', ' ').lower().capitalize()


class Tooltip:
    """Help bubble shown after a short hover over any of the given widgets."""
    DELAY = 350

    def __init__(self, widgets, title, text):
        self.title, self.text, self.tip, self.job = title, text, None, None
        for w in widgets:
            w.bind('<Enter>', self.schedule, add='+')
            w.bind('<Leave>', self.hide, add='+')
            w.bind('<ButtonPress>', self.hide, add='+')

    def schedule(self, e):
        self.cancel()
        self.job = (e.widget, e.widget.after(self.DELAY, lambda: self.show(e.widget)))

    def cancel(self):
        if self.job:
            self.job[0].after_cancel(self.job[1])
            self.job = None

    def show(self, widget):
        self.job = None
        if self.tip:
            return
        x = widget.winfo_pointerx() + 16
        y = widget.winfo_pointery() + 18
        self.tip = tw = tk.Toplevel(widget)
        tw.wm_overrideredirect(True)
        tw.attributes('-topmost', True)
        box = tk.Frame(tw, bg='#26304a', padx=12, pady=9)
        box.pack()
        tk.Label(box, text=self.title, bg='#26304a', fg='#9fc0ff', font=(FONT, 9, 'bold'), anchor='w',
                 justify='left').pack(fill='x')
        tk.Label(box, text=self.text, bg='#26304a', fg='#eef3ff', font=(FONT, 9), wraplength=420, anchor='w',
                 justify='left').pack(fill='x', pady=(3, 0))
        tw.update_idletasks()
        sw, sh = tw.winfo_screenwidth(), tw.winfo_screenheight()
        x = min(x, sw - tw.winfo_width() - 8)
        if y + tw.winfo_height() > sh - 8:
            y = widget.winfo_pointery() - tw.winfo_height() - 12
        tw.wm_geometry('+%d+%d' % (x, y))

    def hide(self, _=None):
        self.cancel()
        if self.tip:
            self.tip.destroy()
            self.tip = None


def game_running():
    try:
        out = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq %s' % GAME_EXE, '/NH'], capture_output=True,
                             text=True, timeout=5, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)).stdout
        return GAME_EXE.lower() in out.lower()
    except Exception:
        return False


class Row:
    def __init__(self, app, parent, name, value, release, shade):
        self.app, self.name, self.release = app, name, release
        lo, hi = RANGES.get(name, (min(0.0, 2 * value), max(1.0, 3 * abs(value))))
        self.var = tk.DoubleVar(value=value)
        self.txt = tk.StringVar(value=self.fmt(value))
        bg = CARD if shade else CARD2
        self.frame = tk.Frame(parent, bg=bg, padx=14, pady=5)
        self.frame.columnconfigure(1, weight=1)
        self.bg = bg
        self.label = tk.Label(self.frame, text=pretty(name), bg=bg, fg=INK, font=(FONT, 10), width=20, anchor='w')
        self.label.grid(row=0, column=0, sticky='w')
        self.scale = ttk.Scale(self.frame, from_=lo, to=hi, variable=self.var, command=self.on_slide,
                               style='Rain.Horizontal.TScale')
        self.scale.grid(row=0, column=1, sticky='ew', padx=10)
        self.entry = ttk.Entry(self.frame, textvariable=self.txt, width=10, justify='right', font=(FONT, 10))
        self.entry.grid(row=0, column=2)
        self.entry.bind('<Return>', self.on_entry)
        self.entry.bind('<FocusOut>', self.on_entry)
        self.hint = tk.Label(self.frame, text='release %s' % self.fmt(release), bg=bg, fg=MUTED, font=(FONT, 8),
                             width=14, anchor='w')
        self.hint.grid(row=0, column=3, padx=(10, 0))
        self.reset = tk.Label(self.frame, text='\u21ba', bg=bg, fg=ACCENT, font=(FONT, 12), cursor='hand2')
        self.reset.grid(row=0, column=4, padx=(4, 0))
        self.reset.bind('<Button-1>', lambda e: self.set(self.release))
        for w in (self.frame, self.label, self.hint):
            w.bind('<MouseWheel>', app.on_wheel)
        help_text = HELP.get(name, 'Keine Beschreibung.')
        self.tooltip = Tooltip((self.label, self.hint), '%s   (release %s)' % (name, self.fmt(release)), help_text)
        self.label.configure(cursor='question_arrow')
        self.refresh()

    @staticmethod
    def fmt(v):
        return ('%.4f' % v).rstrip('0').rstrip('.') if abs(v) < 100 else '%.1f' % v

    def value(self):
        return round(self.var.get(), 5)

    def set(self, v):
        lo, hi = float(self.scale.cget('from')), float(self.scale.cget('to'))
        if v < lo:
            self.scale.configure(from_=v)
        if v > hi:
            self.scale.configure(to=v)
        self.var.set(v)
        self.txt.set(self.fmt(v))
        self.refresh()

    def on_slide(self, _=None):
        lo, hi = float(self.scale.cget('from')), float(self.scale.cget('to'))
        step = (hi - lo) / 500.0
        v = round(round(self.var.get() / step) * step, 5) if step else self.var.get()
        self.var.set(v)
        self.txt.set(self.fmt(v))
        self.refresh()

    def on_entry(self, _=None):
        try:
            self.set(float(self.txt.get().replace(',', '.').rstrip('fF')))
        except ValueError:
            self.txt.set(self.fmt(self.value()))

    def refresh(self):
        changed = abs(self.value() - self.app.saved.get(self.name, self.value())) > 1e-7
        bg = CHANGED if changed else self.bg
        for w in (self.frame, self.label, self.hint, self.reset):
            w.configure(bg=bg)
        self.hint.configure(fg=ACCENT_DARK if abs(self.value() - self.release) > 1e-7 else MUTED)
        self.app.update_dirty()


class App:
    def __init__(self, root, game, modtools):
        self.root, self.game, self.modtools = root, game, modtools
        self.cfi_path = os.path.join(game, 'Engine', *build_dev.CFI.split('/'))
        self.rows, self.saved, self.busy = {}, {}, False
        self.log_q = queue.Queue()

        self.load_release()

        root.title('MoodyRain Tuner')
        root.configure(bg=BG)
        root.geometry('980x860')
        root.minsize(760, 500)
        self.style()
        self.build_ui()
        self.load()
        self.poll_log()
        self.poll_game()

    def load_release(self):
        """Release values = the tuning block of the current SceneRain.patch.json (re-read after Adopt)."""
        cfx = build.apply_patch(build.read_pak(os.path.join(self.game, 'Engine', 'Shaders.pak'), build.CFX))
        self.release_text = build_dev.split_tuning(cfx)[1].decode('utf-8')
        self.release = {it[1]: it[2] for it in parse_cfi(self.release_text) if it[0] == 'define'}

    def style(self):
        s = ttk.Style(self.root)
        s.theme_use('clam')
        s.configure('Rain.Horizontal.TScale', troughcolor='#dfe8f8', background=ACCENT, bordercolor='#dfe8f8',
                    lightcolor=ACCENT, darkcolor=ACCENT_DARK, sliderthickness=16, gripcount=0)
        s.map('Rain.Horizontal.TScale', background=[('active', ACCENT_DARK)])
        s.configure('TEntry', fieldbackground='#f9fbff', bordercolor='#d3ddef', lightcolor='#d3ddef')
        s.configure('Vertical.TScrollbar', troughcolor=BG, background='#d3ddef', bordercolor=BG, arrowcolor=MUTED)

    def button(self, parent, text, cmd, primary=False):
        bg, fg = (ACCENT, 'white') if primary else ('#e1e9f8', INK)
        b = tk.Label(parent, text=text, bg=bg, fg=fg, font=(FONT, 10, 'bold' if primary else 'normal'),
                     padx=16, pady=8, cursor='hand2')
        b.bind('<Button-1>', lambda e: None if self.busy else cmd())
        b.bind('<Enter>', lambda e: b.configure(bg=ACCENT_DARK if primary else '#d3ddef'))
        b.bind('<Leave>', lambda e: b.configure(bg=bg))
        return b

    def build_ui(self):
        head = tk.Frame(self.root, bg=BG, padx=20, pady=14)
        head.pack(fill='x')
        tk.Label(head, text='\u2602  MoodyRain Tuner', bg=BG, fg=INK, font=(FONT, 18, 'bold')).pack(side='left')
        self.game_pill = tk.Label(head, text='', font=(FONT, 9, 'bold'), padx=10, pady=3)
        self.game_pill.pack(side='right')
        self.dirty_lbl = tk.Label(head, text='', bg=BG, fg=ACCENT_DARK, font=(FONT, 9))
        self.dirty_lbl.pack(side='right', padx=12)

        bar = tk.Frame(self.root, bg=BG, padx=20)
        bar.pack(fill='x')
        self.button(bar, '\U0001f327  Build & Install', self.do_build, primary=True).pack(side='left')
        self.button(bar, 'Save .cfi only', self.do_save).pack(side='left', padx=(8, 0))
        self.button(bar, 'Undo unsaved', self.load).pack(side='left', padx=(8, 0))
        self.button(bar, 'All release values', self.do_release).pack(side='left', padx=(8, 0))
        self.button(bar, '\u2713  Adopt & install release', self.do_adopt).pack(side='right')

        body = tk.Frame(self.root, bg=BG, padx=20, pady=12)
        body.pack(fill='both', expand=True)
        self.canvas = tk.Canvas(body, bg=BG, highlightthickness=0)
        sb = ttk.Scrollbar(body, orient='vertical', command=self.canvas.yview)
        self.inner = tk.Frame(self.canvas, bg=BG)
        self.inner.bind('<Configure>', lambda e: self.canvas.configure(scrollregion=self.canvas.bbox('all')))
        win = self.canvas.create_window((0, 0), window=self.inner, anchor='nw')
        self.canvas.bind('<Configure>', lambda e: self.canvas.itemconfigure(win, width=e.width))
        self.canvas.configure(yscrollcommand=sb.set)
        self.canvas.pack(side='left', fill='both', expand=True)
        sb.pack(side='right', fill='y')
        for w in (self.canvas, self.inner):
            w.bind('<MouseWheel>', self.on_wheel)

        foot = tk.Frame(self.root, bg=BG, padx=20, pady=(0))
        foot.pack(fill='x', pady=(0, 14))
        self.status = tk.Label(foot, text='', bg=BG, fg=MUTED, font=(FONT, 9), anchor='w')
        self.status.pack(fill='x')
        self.log = tk.Text(foot, height=9, bg='#26304a', fg='#dce6ff', insertbackground='white', relief='flat',
                           font=('Consolas', 9), padx=10, pady=8, wrap='word')
        self.log.pack(fill='x', pady=(6, 0))
        self.log.tag_configure('err', foreground='#ff9d9d')
        self.log.tag_configure('ok', foreground='#8fe3bf')

    def on_wheel(self, e):
        self.canvas.yview_scroll(int(-e.delta / 120), 'units')

    # ---- data
    def load(self):
        if os.path.exists(self.cfi_path):
            # current shader layout with the loose values (new MR_* values appear, removed ones go)
            self.text, added, dropped = build_dev.merge_tuning(self.release_text,
                                                               open(self.cfi_path, encoding='utf-8').read())
            src = 'loose %s' % self.cfi_path
            if added or dropped:
                src += '  (new: %s, removed: %s - written on the next save/build)' % (
                    ', '.join(added) or '-', ', '.join(dropped) or '-')
        else:
            self.text = self.release_text
            src = 'no loose .cfi yet - showing release values (Build creates it)'
        items = parse_cfi(self.text)
        self.saved = {it[1]: it[2] for it in items if it[0] == 'define'}
        for w in self.inner.winfo_children():
            w.destroy()
        self.rows = {}
        card, shade = None, True
        for it in items:
            if it[0] == 'section' or card is None:
                title = it[1] if it[0] == 'section' else 'Values'
                tk.Label(self.inner, text=title, bg=BG, fg=MUTED, font=(FONT, 9, 'bold'), anchor='w',
                         pady=4).pack(fill='x', pady=(10, 2))
                card = tk.Frame(self.inner, bg=CARD, highlightbackground='#dfe8f8', highlightthickness=1)
                card.pack(fill='x')
                shade = True
                if it[0] == 'section':
                    continue
            _, name, value = it
            row = Row(self, card, name, value, self.release.get(name, value), shade)
            row.frame.pack(fill='x')
            self.rows[name] = row
            shade = not shade
        self.set_status(src)
        self.update_dirty()

    def values(self):
        return {n: r.value() for n, r in self.rows.items()}

    def update_dirty(self):
        if not hasattr(self, 'dirty_lbl'):
            return
        n = sum(1 for k, v in self.values().items() if abs(v - self.saved.get(k, v)) > 1e-7) if self.rows else 0
        self.dirty_lbl.configure(text='%d unsaved change%s' % (n, '' if n == 1 else 's') if n else 'all saved')

    def save(self):
        self.text = write_values(self.text, self.values())
        os.makedirs(os.path.dirname(self.cfi_path), exist_ok=True)
        with open(self.cfi_path, 'w', encoding='utf-8', newline='') as f:
            f.write(self.text)
        self.saved = self.values()
        for r in self.rows.values():
            r.refresh()

    # ---- actions
    def do_save(self):
        self.save()
        self.set_status('saved %s' % self.cfi_path)
        self.write_log('saved .cfi - Build & Install to compile it in, then restart the game\n', 'ok')

    def do_release(self):
        for n, r in self.rows.items():
            r.set(self.release.get(n, r.value()))
        self.set_status('release values loaded - Build & Install to try them')

    def do_build(self):
        if game_running() and not messagebox.askokcancel(
                'Game is running', 'KCD2 is running, so the pak is locked and the install will fail.\n\n'
                'Close the game first, then press OK.'):
            return
        if game_running():
            return self.write_log('game still running - build cancelled\n', 'err')
        self.save()
        self.run([sys.executable, '-I', BUILD_DEV, '--game', self.game, '--modtools', self.modtools],
                 'Building dev pak (ShaderCacheGen, ~1 min)...')

    def do_adopt(self):
        """Values -> SceneRain.patch.json, then build the release pak (build.py) and install it in the game."""
        if not messagebox.askyesno(
                'Adopt into patch', 'Write the current values into src/shader/SceneRain.patch.json (the release '
                'shader), build the release pak and install it in the game?\n\n'
                'The game then runs the release version (the dev pak is replaced).'):
            return
        if game_running():
            return messagebox.showwarning('Game is running', 'Close KCD2 first: the pak is locked while it runs.')
        self.save()
        self.run([[sys.executable, '-I', BUILD_DEV, '--adopt', self.cfi_path],
                  [sys.executable, '-I', BUILD, '--game', self.game, '--modtools', self.modtools],
                  self.install_release],
                 'Adopting values, building and installing the release pak (~1 min)...',
                 on_success=self.after_adopt)

    def install_release(self):
        src = os.path.join(build.PKG, 'Engine', 'MoodyRain.pak')
        dst = os.path.join(self.game, 'Engine', 'MoodyRain.pak')
        shutil.copyfile(src, dst)
        lines = ['- installed release pak %s\n' % dst]
        cfg = open(os.path.join(self.game, 'Data', 'pak.cfg'), encoding='utf-8', errors='replace').read()
        if 'engine\\moodyrain.pak' not in cfg.lower():
            lines.append('WARNING: Data\\pak.cfg has no line engine\\MoodyRain.pak - the game will not load it\n')
        return lines

    def after_adopt(self):
        self.load_release()
        self.load()
        self.set_status('release pak installed with the adopted values - start the game')

    def run(self, steps, msg, on_success=None):
        """Run steps in order (command lists or Python callables returning log lines); stop at the first failure."""
        if isinstance(steps[0], str):
            steps = [steps]
        self.busy = True
        self.set_status(msg)

        def work():
            code = 0
            for step in steps:
                try:
                    if callable(step):
                        for line in step() or []:
                            self.log_q.put((line, None))
                        continue
                    self.log_q.put(('\n$ %s\n' % ' '.join(os.path.basename(c) if i < 2 else c
                                                          for i, c in enumerate(step)), None))
                    p = subprocess.Popen(step, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                         encoding='utf-8', errors='replace', cwd=build.ROOT,
                                         creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                    for line in p.stdout:
                        self.log_q.put((line, None))
                    code = p.wait()
                except Exception as e:  # noqa: BLE001
                    self.log_q.put(('%s\n' % e, None))
                    code = 1
                if code:
                    break
            self.log_q.put(('done', (code, on_success)))
        threading.Thread(target=work, daemon=True).start()

    def poll_log(self):
        try:
            while True:
                line, code = self.log_q.get_nowait()
                if line == 'done':
                    self.busy = False
                    code, on_success = code
                    if code == 0:
                        self.write_log('\u2714 done\n', 'ok')
                        self.set_status('done - start the game and look at the rain')
                        if on_success:
                            on_success()
                    else:
                        self.write_log('\u2716 failed (exit %s)\n' % code, 'err')
                        self.set_status('failed - see log')
                else:
                    self.write_log(line, 'err' if re.search(r'error|failed|traceback', line, re.I) else None)
        except queue.Empty:
            pass
        self.root.after(100, self.poll_log)

    def poll_game(self):
        def check():
            running = game_running()
            self.root.after(0, lambda: self.game_pill.configure(
                text='\u25cf game running' if running else '\u25cf game closed',
                bg='#fde4e4' if running else '#dcf5ea', fg=WARN if running else OK))
        threading.Thread(target=check, daemon=True).start()
        self.root.after(3000, self.poll_game)

    def write_log(self, s, tag=None):
        self.log.insert('end', s, tag)
        self.log.see('end')

    def set_status(self, s):
        self.status.configure(text=s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--game', default=DEFAULT_GAME)
    ap.add_argument('--modtools', default=DEFAULT_MODTOOLS)
    a = ap.parse_args()
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:  # noqa: BLE001
        pass
    root = tk.Tk()
    App(root, a.game, a.modtools)
    root.mainloop()


if __name__ == '__main__':
    main()

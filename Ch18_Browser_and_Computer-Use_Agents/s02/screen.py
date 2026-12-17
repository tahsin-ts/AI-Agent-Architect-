# A virtual desktop: one invented app ("Dispatch Desk") drawn on displays with different sizes and
# scale factors. Element boxes are in logical points, as the OS click API expects. Two behaviours
# from the first month: the window can move (origin), and the app can redraw late (redraw_ms).
from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
DISPLAYS = {                       # name: (logical width, logical height, scale factor)
    "office-1280x800@1x": (1280, 800, 1.0),
    "laptop-1920x1080@1x": (1920, 1080, 1.0),
    "windows-1536x864@1.25x": (1536, 864, 1.25),
    "macbook-1440x900@2x": (1440, 900, 2.0),
}

def layout():
    """(label, kind, x, y, w, h) in logical points relative to the window; same on every display."""
    els = []
    for i, t in enumerate(["New", "Open", "Save", "Print", "Refresh", "Filter", "Export", "Settings"]):
        els.append((t, "icon", 60 + i * 28, 46, 18, 18))
    for i, t in enumerate(["Loads", "Drivers", "Invoices"]):
        els.append((t, "tab", 60 + i * 96, 84, 88, 26))
    for r, ref in enumerate(["TW-88410", "TW-88411", "TW-88412", "TW-88413", "TW-88414", "TW-88415"]):
        y = 132 + r * 30
        els.append((f"Select {ref}", "check", 64, y + 5, 16, 16))
        els.append((ref, "text", 92, y + 6, 90, 14))
        els.append((f"Edit {ref}", "link", 520, y + 6, 30, 14))
    for i, t in enumerate(["Assign driver", "Mark delivered", "Cancel load"]):
        els.append((t, "button", 60 + i * 132, 330, 120, 30))
    return els

class Screen:
    def __init__(self, display, redraw_ms=0):
        self.name = display
        self.w, self.h, self.scale = DISPLAYS[display]
        self.base, self.on, self.shown = layout(), set(), set()
        self.ox = self.oy = 0                   # window origin in logical points
        self.redraw_ms, self.clock, self.due = redraw_ms, 0, None
        self.clicks = []
    @property
    def els(self):
        return [(l, k, x + self.ox, y + self.oy, w, h) for l, k, x, y, w, h in self.base]
    def move_window(self, dx, dy):
        self.ox += dx; self.oy += dy
    def set_display(self, display):
        self.name = display; self.w, self.h, self.scale = DISPLAYS[display]
    def tick(self, ms):
        self.clock += ms
        if self.due is not None and self.clock >= self.due:
            self.shown, self.due = set(self.on), None
    def hit(self, x, y):
        for e in self.els:
            if e[1] != "text" and e[2] <= x < e[2] + e[4] and e[3] <= y < e[3] + e[5]: return e
        return None
    def press(self, x, y):
        e = self.hit(x, y); self.clicks.append((x, y, e[0] if e else None))
        if e: self.on ^= {e[0]}
        if self.redraw_ms: self.due = self.clock + self.redraw_ms
        else: self.shown = set(self.on)
        return e
    def render(self):
        """Screenshot at physical resolution, as the OS returns it; shows what the app has drawn."""
        s = self.scale
        img = Image.new("RGB", (round(self.w * s), round(self.h * s)), "#EEF2F6")
        d = ImageDraw.Draw(img)
        d.rectangle([(40 + self.ox) * s, (26 + self.oy) * s, (600 + self.ox) * s, (380 + self.oy) * s],
                    fill="white", outline="#9AA9BA")
        for label, kind, x, y, w, h in self.els:
            box = [x * s, y * s, (x + w) * s, (y + h) * s]
            on = label in self.shown
            f = ImageFont.truetype(FONT, round((9 if kind in ("icon", "check") else 11) * s))
            shown = {"icon": label[:2], "check": "✓" if on else "", "link": "Edit"}.get(kind, label)
            if kind != "text":
                d.rectangle(box, fill="#1D6FB8" if on else "#F7FAFC", outline="#5B7290")
            d.text(((x + w / 2) * s, (y + h / 2) * s), shown, font=f, anchor="mm",
                   fill="white" if on else "#0F1E33")
        return img

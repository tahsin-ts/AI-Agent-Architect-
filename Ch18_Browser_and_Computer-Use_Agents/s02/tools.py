# Q1 and Q2: the computer-use tool layer between model and OS.
from PIL import ImageDraw, ImageFont
from screen import Screen, FONT

MAX_W, MAX_H = 1280, 800     # largest image the model is sent [A]

class ComputerTool:
    def __init__(self, screen: Screen, map_coords=True):
        self.s, self.map = screen, map_coords

    # ---- Q1: one screenshot, and where its pixels land
    def screenshot(self):
        img = self.s.render()                    # physical pixels
        self.ratio = max(img.width / MAX_W,
                         img.height / MAX_H, 1.0)
        self.k = self.s.scale / self.ratio       # points -> image
        self.image_k = self.k                    # (what the mock reads)
        size = (round(img.width / self.ratio),
                round(img.height / self.ratio))
        return img.resize(size)

    def to_logical(self, x, y):
        """Image pixels the model saw -> logical points."""
        if not self.map:              # today: image px used as pts
            return x, y
        return x / self.k, y / self.k

    def click(self, x, y):
        return self.s.press(*self.to_logical(x, y))

    # ---- Q2: set-of-marks, a number on every clickable element
    def marks(self):
        clickable = [e for e in self.s.els if e[1] != "text"]
        return {i + 1: e for i, e in enumerate(clickable)}

    def marked_screenshot(self):
        img, k = self.screenshot(), self.k
        d, f = ImageDraw.Draw(img), ImageFont.truetype(FONT, 10)
        for n, (_, _, x, y, w, h) in self.marks().items():
            d.rectangle([x * k, y * k, (x + w) * k, (y + h) * k],
                        outline="#E0245E", width=2)
            d.rectangle([x * k - 1, y * k - 12, x * k + 17, y * k],
                        fill="#E0245E")
            d.text((x * k + 1, y * k - 12), str(n), font=f,
                   fill="white")
        return img

    def click_mark(self, n):
        _, _, x, y, w, h = self.marks()[n]
        return self.s.press(x + w / 2, y + h / 2)  # centre, points

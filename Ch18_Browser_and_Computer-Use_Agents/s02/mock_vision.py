# Stand-in for a vision model. No model runs: a real one reads the pixels; this mock is told the
# true box of the label and answers in the pixels of the image it was shown, with a seeded error.
import random

class MockVision:
    def __init__(self, seed=1, sd=3.0):
        self.rng, self.sd = random.Random(seed), sd     # sd: assumed error in image pixels
    def point(self, tool, label):
        """'Click on <label>' -> (x, y) in the pixels of the last screenshot."""
        _, _, x, y, w, h = next(e for e in tool.s.els if e[0] == label)
        k = tool.image_k                                 # how the image really maps to points
        return ((x + w / 2) * k + self.rng.gauss(0, self.sd),
                (y + h / 2) * k + self.rng.gauss(0, self.sd))
    def pick_mark(self, tool, label):
        """'Which number is <label>?' -> a mark number. This mock always reads it right."""
        return next(n for n, e in tool.marks().items() if e[0] == label)

def _point_in_crop(self, tool, label, left, top):
    """Same mock, shown a crop at full resolution: answers in crop pixels, same pixel error."""
    _, _, x, y, w, h = next(e for e in tool.s.els if e[0] == label)
    s = tool.s.scale
    return ((x + w / 2) * s - left + self.rng.gauss(0, self.sd),
            (y + h / 2) * s - top + self.rng.gauss(0, self.sd))
MockVision.point_in_crop = _point_in_crop

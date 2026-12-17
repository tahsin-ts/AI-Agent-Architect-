# Q3: a click you can trust - a point, checked by a second shot.
from PIL import ImageChops

SMALL = 16        # targets under 16 image px go straight to marks

def changed(before, after, box, k):
    """Did the pixels inside the target change after the click?"""
    x, y, w, h = box
    crop = (round(x * k), round(y * k),
            round((x + w) * k), round((y + h) * k))
    diff = ImageChops.difference(before.crop(crop),
                                 after.crop(crop))
    return diff.getbbox() is not None

def click_point(tool, model, label):
    tool.screenshot()
    return tool.click(*model.point(tool, label))

def click_mark(tool, model, label):
    tool.marked_screenshot()
    return tool.click_mark(model.pick_mark(tool, label))

def click_verified(tool, model, label):
    e = next(e for e in tool.s.els if e[0] == label)
    before = tool.screenshot()
    if min(e[4], e[5]) * tool.k < SMALL:
        return click_mark(tool, model, label), "mark"
    hit = tool.click(*model.point(tool, label))
    after = tool.screenshot()
    if changed(before, after, e[2:], tool.k):
        return hit, "point, verified"
    return click_mark(tool, model, label), "missed, then mark"

# 5.7 alternative: zoom and point again, no marks.
# Point on the shrunk screenshot, then send a full-resolution
# crop around that point and ask again. Two model calls.
CROP = 160                     # crop side in physical pixels

def click_zoom(tool, model, label):
    tool.screenshot()
    x, y = tool.to_logical(*model.point(tool, label))
    s = tool.s.scale                      # points -> physical
    left, top = x * s - CROP / 2, y * s - CROP / 2
    cx, cy = model.point_in_crop(tool, label, left, top)
    return tool.s.press((left + cx) / s, (top + cy) / s)

"""Very small chart helpers drawn on a tkinter Canvas (no matplotlib needed)."""

PAD_L, PAD_R, PAD_T, PAD_B = 55, 15, 30, 40


def _ticks(lo, hi, count=5, integer=False):
    if hi == lo:
        hi = lo + 1
    step = (hi - lo) / count
    if integer:                                   # whole-number ticks (squares, generations)
        step = max(1, round(step))
        out, t = [], lo
        while t <= hi:
            out.append(t)
            t += step
        return out
    return [lo + i * step for i in range(count + 1)]


def _fmt(v, top):
    return f"{v:.0f}" if top > 5 else (f"{v:.1f}" if top >= 1 else f"{v:.3f}")


def line_chart(canvas, series, title, xlabel, ylabel, ymin, ymax, xmax):
    """series: list of dicts {points: [(x, y)...], color, width, dash(optional), label(optional)}."""
    canvas.update_idletasks()
    w, h = int(canvas["width"]), int(canvas["height"])
    canvas.delete("all")
    x0, x1, y0, y1 = PAD_L, w - PAD_R, h - PAD_B, PAD_T
    canvas.create_text(w / 2, 12, text=title, font=("Arial", 10, "bold"))
    xmax = max(xmax, 1)
    if ymax <= ymin:
        ymax = ymin + 1

    def px(x):
        return x0 + (x1 - x0) * x / xmax

    def py(y):
        return y0 - (y0 - y1) * (y - ymin) / (ymax - ymin)

    step = max(1, round((ymax - ymin) / 5))
    for t in range(int(ymax), int(ymin) - 1, -step):          # ticks counted down from the top value
        canvas.create_line(x0, py(t), x1, py(t), fill="#e0e0e0")
        canvas.create_text(x0 - 5, py(t), text=f"{t:.0f}", anchor="e", font=("Arial", 8))
    for t in _ticks(0, xmax, integer=True):
        canvas.create_line(px(t), y0, px(t), y0 + 4)
        canvas.create_text(px(t), y0 + 12, text=f"{t:.0f}", font=("Arial", 8))
    canvas.create_line(x0, y0, x1, y0)
    canvas.create_line(x0, y0, x0, y1)
    canvas.create_text((x0 + x1) / 2, h - 8, text=xlabel, font=("Arial", 9))
    canvas.create_text(12, (y0 + y1) / 2, text=ylabel, font=("Arial", 9), angle=90)

    for s in series:
        pts = []
        for x, y in s["points"]:
            pts += [px(x), py(y)]
        if len(pts) >= 4:
            canvas.create_line(*pts, fill=s["color"], width=s.get("width", 1),
                               dash=s.get("dash"))
        elif len(pts) == 2:
            canvas.create_oval(pts[0] - 2, pts[1] - 2, pts[0] + 2, pts[1] + 2, fill=s["color"],
                               outline=s["color"])
    ly = y0 - 30                                  # legend (only series with a label), bottom right
    for s in series:
        if s.get("label"):
            canvas.create_line(x1 - 150, ly, x1 - 130, ly, fill=s["color"], width=s.get("width", 1),
                               dash=s.get("dash"))
            canvas.create_text(x1 - 126, ly, text=s["label"], anchor="w", font=("Arial", 8))
            ly += 13


def bar_chart(canvas, categories, series, title, xlabel, xmax=None):
    """Horizontal grouped bars. series: list of (name, color, [value per category or None]);
    color may be a list (one colour per category) for a single series."""
    canvas.update_idletasks()
    w, h = int(canvas["width"]), int(canvas["height"])
    canvas.delete("all")
    left, right, top, bottom = 170, 20, 30, 40
    canvas.create_text(w / 2, 12, text=title, font=("Arial", 10, "bold"))
    vals = [v for _, _, vs in series for v in vs if v is not None]
    xmax = xmax or (max(vals) * 1.1 if vals and max(vals) > 0 else 1)
    plot_w = w - left - right
    row_h = (h - top - bottom) / max(len(categories), 1)
    bar_h = min(18, (row_h - 6) / max(len(series), 1))

    for t in _ticks(0, xmax):
        x = left + plot_w * t / xmax
        canvas.create_line(x, top, x, h - bottom, fill="#e0e0e0")
        canvas.create_text(x, h - bottom + 10, text=_fmt(t, xmax), font=("Arial", 8))
    canvas.create_text(left + plot_w / 2, h - 10, text=xlabel, font=("Arial", 9))
    for i, cat in enumerate(categories):
        cy = top + row_h * (i + 0.5)
        canvas.create_text(left - 6, cy, text=cat, anchor="e", font=("Arial", 8))
        for j, (name, color, vs) in enumerate(series):
            v = vs[i]
            if v is None:
                continue
            by = cy - bar_h * len(series) / 2 + j * bar_h
            canvas.create_rectangle(left, by, left + plot_w * v / xmax, by + bar_h - 1,
                                    fill=color[i] if isinstance(color, list) else color, outline="")
            canvas.create_text(left + plot_w * v / xmax + 3, by + bar_h / 2,
                               text=_fmt(v, xmax),
                               anchor="w", font=("Arial", 7))
    canvas.create_line(left, top, left, h - bottom)
    lx = w - 20                                    # legend: top right, on the title row
    for name, color, _ in (reversed(series) if len(series) > 1 else []):
        lx -= 18 + 6 * len(name)
        canvas.create_rectangle(lx, 6, lx + 10, 16, fill=color, outline="")
        canvas.create_text(lx + 13, 11, text=name, anchor="w", font=("Arial", 8))

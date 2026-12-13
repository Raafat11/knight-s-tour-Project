"""The three analysis tabs of the interface: Plots, Compare and Design Choices.

Each tab runs its experiment in a background thread (so the window stays responsive) and shows
the result as a table and/or a chart drawn on a tkinter Canvas.
"""
import queue
import random
import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox

from algorithms import genetic
from algorithms.backtracking import solve_knight
from algorithms.genetic import genetic_solve
from algorithms.memetic import memetic_solve
from gui import charts
from gui.experiments import (FACTORS, build_params, run_batch, verify_tour)

GA_COLOR, MA_COLOR, BT_COLOR = "#d95f02", "#1b7837", "#3b6fb6"
MA_ONLY = {"Local search (tries / cut)"}          # factors that only make sense for the MA


class Task:
    """Runs work(stop_event, progress_cb) in a thread; calls on_done(result) in the Tk thread."""

    def __init__(self, app, work, on_done, status):
        self.app, self.work, self.on_done, self.status = app, work, on_done, status
        self.q = queue.Queue()
        self.stop = threading.Event()

    def start(self):
        self.app.set_busy(True, self.stop)
        threading.Thread(target=self._run, daemon=True).start()
        self.app.root.after(100, self._poll)

    def _run(self):
        try:
            self.q.put(("done", self.work(self.stop, lambda m: self.q.put(("msg", m)))))
        except Exception as e:                      # show the error instead of dying silently
            self.q.put(("error", e))

    def _poll(self):
        finished = False
        while True:
            try:
                kind, val = self.q.get_nowait()
            except queue.Empty:
                break
            if kind == "msg":
                self.status.set(val)
            elif kind == "error":
                finished = True
                self.status.set("Error")
                messagebox.showerror("Error", str(val))
            else:
                finished = True
                self.on_done(val)
        if finished:
            self.app.set_busy(False)
        else:
            self.app.root.after(100, self._poll)


def read_int(var, name, lo, hi):
    try:
        v = var.get()
    except tk.TclError:
        messagebox.showerror("Error", f"{name} must be a whole number")
        return None
    if v < lo or v > hi:
        messagebox.showerror("Error", f"{name} must be between {lo} and {hi}")
        return None
    return v


def read_size(var, lo=5, hi=40):
    n = read_int(var, "Board size", 1, hi)
    if n is None:
        return None
    if n in (2, 3, 4):
        messagebox.showinfo("No tour", f"No knight's tour exists on a {n}x{n} board")
        return None
    if n < lo:
        messagebox.showerror("Error", f"Board size must be at least {lo} for this test")
        return None
    return n


class _Tab(ttk.Frame):
    """Common input bar: board size, runs, max generations, unguided checkbox, Run / Stop."""

    def __init__(self, nb, app, title, n=6, runs=5, gens=100, guided=False, extra_label=None):
        super().__init__(nb)
        nb.add(self, text=title)
        self.app = app
        self.n, self.runs, self.gens = tk.IntVar(value=n), tk.IntVar(value=runs), tk.IntVar(value=gens)
        self.unguided = tk.BooleanVar(value=not guided)
        self.status = tk.StringVar(value="Ready")
        bar = ttk.Frame(self)
        bar.pack(fill="x", padx=8, pady=6)
        for col, (text, var, w) in enumerate([("Board size", self.n, 4), ("Runs", self.runs, 4),
                                              ("Max generations", self.gens, 6)]):
            ttk.Label(bar, text=text).grid(row=0, column=col * 2, padx=(8, 2))
            ttk.Entry(bar, textvariable=var, width=w).grid(row=0, column=col * 2 + 1)
        self.bar = bar
        ttk.Checkbutton(bar, text="Unguided (no Warnsdorff)", variable=self.unguided
                        ).grid(row=0, column=6, padx=10)
        self.run_btn = ttk.Button(bar, text="Run", command=self.run)
        self.run_btn.grid(row=0, column=7, padx=4)
        self.stop_btn = ttk.Button(bar, text="Stop", command=app.stop_task, state="disabled")
        self.stop_btn.grid(row=0, column=8)
        app.register(self.run_btn, self.stop_btn)
        ttk.Label(self, textvariable=self.status).pack(anchor="w", padx=10)

    @property
    def is_guided(self):
        return not self.unguided.get()


# ======================================================================= Plots
class PlotsTab(_Tab):
    """GA and MA performance across the generations: two separate plots."""

    def __init__(self, nb, app):
        super().__init__(nb, app, "GA / MA Plots", n=6, runs=5, gens=60, guided=False)
        ttk.Label(self, text="Thin lines: best path of each run. Thick line: mean of the best path. "
                             "Dashed: mean of the population average. Finished runs are carried "
                             "forward at their final value.", wraplength=820).pack(anchor="w", padx=10)
        row = ttk.Frame(self)
        row.pack(padx=8, pady=6)
        self.ga_canvas = tk.Canvas(row, width=430, height=330, bg="white")
        self.ma_canvas = tk.Canvas(row, width=430, height=330, bg="white")
        self.ga_canvas.pack(side="left", padx=4)
        self.ma_canvas.pack(side="left", padx=4)
        self.summary = ttk.Label(self, text="")
        self.summary.pack(anchor="w", padx=10)

    def run(self):
        n, runs, gens = read_size(self.n), None, None
        if n is None:
            return
        runs = read_int(self.runs, "Runs", 1, 50)
        gens = read_int(self.gens, "Max generations", 1, 800)
        if runs is None or gens is None:
            return
        guided = self.is_guided

        def work(stop, say):
            old = genetic.GUIDED
            genetic.GUIDED = guided
            res = {"GA": [], "MA": []}
            try:
                for i in range(runs):
                    for name, fn in (("GA", genetic_solve), ("MA", memetic_solve)):
                        if stop.is_set():
                            return res
                        say(f"Running {name}, run {i + 1}/{runs} ...")
                        random.seed(1000 + i)
                        hist = []
                        best = fn(n, generations=gens, history=hist)
                        res[name].append((hist, verify_tour(best, n)))
            finally:
                genetic.GUIDED = old
            return res

        self.status.set("Running ...")
        Task(self.app, work, lambda r: self.show(r, n), self.status).start()

    def show(self, res, n):
        total = n * n
        for name, canvas, color in (("GA", self.ga_canvas, GA_COLOR), ("MA", self.ma_canvas, MA_COLOR)):
            runs = res[name]
            if not runs:
                continue
            length = max(len(h) for h, _ in runs)

            def carried(h, k):          # value of a run at generation g (carried forward)
                return [h[min(g, len(h) - 1)][k] for g in range(length)]
            best = [carried(h, 0) for h, _ in runs]
            avg = [carried(h, 1) for h, _ in runs]
            mean_best = [sum(b[g] for b in best) / len(best) for g in range(length)]
            mean_avg = [sum(a[g] for a in avg) / len(avg) for g in range(length)]
            lo = min(min(a) for a in avg)
            lo = max(0, int(lo * 0.9))
            series = [dict(points=list(enumerate(b, 1)), color="#c8c8c8", width=1) for b in best]
            series.append(dict(points=list(enumerate(mean_avg, 1)), color=color, width=2, dash=(4, 3),
                               label="population average"))
            series.append(dict(points=list(enumerate(mean_best, 1)), color=color, width=3,
                               label="best path (mean)"))
            charts.line_chart(canvas, series, f"{'Genetic' if name == 'GA' else 'Memetic'} Algorithm "
                              f"- {n}x{n}", "generation", "squares visited", lo, total, length)
        txt = []
        for name in ("GA", "MA"):
            r = res[name]
            if r:
                ok = sum(1 for _, s in r if s)
                gl = [len(h) for h, s in r if s]
                txt.append(f"{name}: solved {ok}/{len(r)}"
                           + (f", avg generations {sum(gl) / len(gl):.1f}" if gl else ""))
        self.summary.config(text="   |   ".join(txt))
        self.status.set("Done")


# ===================================================================== Compare
class CompareTab(_Tab):
    """Backtracking vs GA vs MA on the same board."""

    def __init__(self, nb, app):
        super().__init__(nb, app, "Compare", n=12, runs=5, gens=100, guided=True)
        cols = ("Algorithm", "Solved", "Avg time (s)", "Avg generations", "Avg squares", "Valid tours")
        self.tree = ttk.Treeview(self, columns=cols, show="headings", height=4)
        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=130, anchor="center")
        self.tree.pack(padx=10, pady=6, fill="x")
        row = ttk.Frame(self)
        row.pack(padx=8)
        self.c1 = tk.Canvas(row, width=430, height=230, bg="white")
        self.c2 = tk.Canvas(row, width=430, height=230, bg="white")
        self.c1.pack(side="left", padx=4)
        self.c2.pack(side="left", padx=4)
        ttk.Label(self, wraplength=840, text=(
            "Backtracking is deterministic (always starts at (0,0), time = average of 3 repetitions); "
            "GA and MA are repeated 'Runs' times with fixed seeds. 'Valid tours' re-checks every "
            "returned path: all n*n squares exactly once and every step a legal knight move.")
        ).pack(anchor="w", padx=10, pady=4)

    def run(self):
        n = read_size(self.n)
        if n is None:
            return
        runs = read_int(self.runs, "Runs", 1, 50)
        gens = read_int(self.gens, "Max generations", 1, 800)
        if runs is None or gens is None:
            return
        guided = self.is_guided

        def work(stop, say):
            rows = []
            say("Running Backtracking ...")
            times, ok = [], 0
            for _ in range(3):
                t = time.time()
                p = solve_knight(n)
                times.append(time.time() - t)
                ok += verify_tour(p, n)
            rows.append(("Backtracking", f"{'1/1' if ok == 3 else '0/1'}", sum(times) / 3, "-", len(p), f"{ok}/3"))
            old = genetic.GUIDED
            genetic.GUIDED = guided
            try:
                for name, fn in (("Genetic", genetic_solve), ("Memetic", memetic_solve)):
                    ts, gl, cov, valid = [], [], [], 0
                    for i in range(runs):
                        if stop.is_set():
                            break
                        say(f"Running {name}, run {i + 1}/{runs} ...")
                        random.seed(1000 + i)
                        hist = []
                        t = time.time()
                        best = fn(n, generations=gens, history=hist)
                        ts.append(time.time() - t)
                        gl.append(len(hist))
                        cov.append(len(set(best)))
                        valid += verify_tour(best, n)
                    k = len(ts)
                    if k:
                        solved_g = [g for g, c in zip(gl, cov) if c == n * n]
                        rows.append((name, f"{len(solved_g)}/{k}", sum(ts) / k,
                                     f"{sum(solved_g) / len(solved_g):.1f}" if solved_g else "-",
                                     f"{sum(cov) / k:.1f}", f"{valid}/{k}"))
            finally:
                genetic.GUIDED = old
            return rows

        self.status.set("Running ...")
        Task(self.app, work, lambda r: self.show(r, n), self.status).start()

    def show(self, rows, n):
        self.tree.delete(*self.tree.get_children())
        for r in rows:
            self.tree.insert("", "end", values=(r[0], r[1], f"{r[2]:.3f}", r[3], r[4], r[5]))
        names = [r[0] for r in rows]
        rate = [100.0 * int(r[1].split("/")[0]) / int(r[1].split("/")[1]) for r in rows]
        colors = {"Backtracking": BT_COLOR, "Genetic": GA_COLOR, "Memetic": MA_COLOR}
        for canvas, vals, title, xl in ((self.c1, rate, f"Success rate - {n}x{n}", "% of runs with a full tour"),
                                        (self.c2, [r[2] for r in rows], f"Average time - {n}x{n}", "seconds")):
            charts.bar_chart(canvas, names, [("", [colors[nm] for nm in names], vals)], title, xl,
                             xmax=100 if canvas is self.c1 else None)
        self.status.set("Done")


# =============================================================== Design choices
class ChoicesTab(_Tab):
    """Effect of parent selection, crossover, mutation, population, elitism / survivors, local search."""

    def __init__(self, nb, app):
        super().__init__(nb, app, "Design Choices", n=6, runs=10, gens=100, guided=False)
        self.factor = tk.StringVar(value="Parent selection")
        self.limit = tk.IntVar(value=5)
        ttk.Label(self.bar, text="Choice").grid(row=1, column=0, pady=4)
        ttk.Combobox(self.bar, textvariable=self.factor, values=list(FACTORS), state="readonly",
                     width=26).grid(row=1, column=1, columnspan=3, sticky="w")
        ttk.Label(self.bar, text="Time limit per run (s)").grid(row=1, column=4, columnspan=2)
        ttk.Entry(self.bar, textvariable=self.limit, width=4).grid(row=1, column=6, sticky="w")
        cols = ("Configuration", "GA solved %", "GA avg gens", "MA solved %", "MA avg gens")
        self.tree = ttk.Treeview(self, columns=cols, show="headings", height=6)
        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=170 if c == "Configuration" else 110, anchor="center")
        self.tree.pack(padx=10, pady=4, fill="x")
        self.canvas = tk.Canvas(self, width=860, height=270, bg="white")
        self.canvas.pack(padx=8)
        ttk.Label(self, wraplength=840, text=(
            "One choice is changed at a time from the default. Use the unguided mode to see a real "
            "evolution (with Warnsdorff the GA/MA finish in 2-3 generations and every choice looks the "
            "same). Few runs -> only large differences are meaningful; avg gens counts solved runs only.")
        ).pack(anchor="w", padx=10, pady=2)

    def run(self):
        n = read_size(self.n)
        if n is None:
            return
        runs = read_int(self.runs, "Runs", 1, 100)
        gens = read_int(self.gens, "Max generations", 1, 800)
        limit = read_int(self.limit, "Time limit", 1, 600)
        if None in (runs, gens, limit):
            return
        guided, factor = self.is_guided, self.factor.get()
        algos = ["MA"] if factor in MA_ONLY else ["GA", "MA"]
        configs = FACTORS[factor]
        total = len(configs) * len(algos) * runs

        def work(stop, say):
            out, done = [], 0
            for label, common, ga_only, ma_only in configs:
                row = {"label": label}
                for algo in algos:
                    params = build_params(algo, common, ga_only, ma_only)
                    base = done

                    def prog(i, _r, base=base, label=label, algo=algo):
                        say(f"{factor}: {label} / {algo}  ({base + i}/{total} runs)")
                    row[algo] = run_batch(n, params, runs, gens, limit, guided, stop, prog)
                    done += runs
                    if stop.is_set():
                        break
                out.append(row)
                if stop.is_set():
                    break
            return out

        self.tree.delete(*self.tree.get_children())
        self.status.set("Running ...")
        Task(self.app, work, lambda r: self.show(r, algos, factor, n), self.status).start()

    def show(self, rows, algos, factor, n):
        def cell(r, a):
            if a not in r or not r[a]["runs"]:
                return "n/a (MA only)", "n/a"
            s = r[a]
            return f"{s['rate']:.0f}% ({s['solved']}/{s['runs']})", (f"{s['avg_gens']:.0f}" if s["avg_gens"] else "-")
        for r in rows:
            g, m = cell(r, "GA"), cell(r, "MA")
            self.tree.insert("", "end", values=(r["label"], g[0], g[1], m[0], m[1]))
        series = []
        for a, color in (("GA", GA_COLOR), ("MA", MA_COLOR)):
            if a in algos:
                series.append((a, color, [r[a]["rate"] if a in r and r[a]["runs"] else None for r in rows]))
        charts.bar_chart(self.canvas, [r["label"] for r in rows], series,
                         f"{factor} - solved runs ({n}x{n})", "% of runs that found a full tour", xmax=100)
        self.status.set("Done" if len(rows) == len(FACTORS[factor]) else "Stopped (partial result)")

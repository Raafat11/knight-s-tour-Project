import tkinter as tk
from tkinter import ttk, messagebox
import time

from algorithms.backtracking import solve_knight
from algorithms.genetic import genetic_solve
from algorithms.memetic import memetic_solve
from gui.analysis import PlotsTab, CompareTab, ChoicesTab

class KnightGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Knight's Tour Solver")

        self.size = tk.IntVar(value=8)
        self.algorithm = tk.StringVar(value="Backtracking")
        self.speed = tk.DoubleVar(value=0.2)

        self.buttons = []          # buttons that are disabled while a background test is running
        self.stop_event = None
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill="both", expand=True)
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Solver")

        frame = ttk.Frame(tab)
        frame.pack(pady=10)

        ttk.Label(frame, text="Board Size").grid(row=0,column=0)
        ttk.Entry(frame, textvariable=self.size, width=5).grid(row=0,column=1)

        ttk.Label(frame, text="Algorithm").grid(row=1,column=0)
        ttk.Combobox(frame, textvariable=self.algorithm,
                     values=["Backtracking","Genetic","Memetic"],
                     state="readonly").grid(row=1,column=1)

        ttk.Label(frame, text="Speed").grid(row=2,column=0)
        ttk.Scale(frame, from_=0.01, to=1.0,
                  variable=self.speed, orient="horizontal").grid(row=2,column=1)

        start_btn = ttk.Button(frame, text="Start", command=self.start)
        start_btn.grid(row=0,column=2,padx=10)
        compare_btn = ttk.Button(frame, text="Compare", command=self.compare)
        compare_btn.grid(row=1,column=2)
        self.register(start_btn, compare_btn)

        self.info = ttk.Label(tab, text="")
        self.info.pack()

        self.canvas = tk.Canvas(tab, width=600, height=600)
        self.canvas.pack()

        # analysis tabs: plots of GA/MA per generation, comparison, effect of design choices
        PlotsTab(self.notebook, self)
        CompareTab(self.notebook, self)
        ChoicesTab(self.notebook, self)

    # ---- helpers for the background tests (analysis tabs) ----
    def register(self, *buttons):
        self.buttons.extend(buttons)

    def set_busy(self, busy, stop_event=None):
        self.stop_event = stop_event if busy else None
        for b in self.buttons:
            text = b.cget("text")
            if text == "Stop":
                b.config(state="normal" if busy else "disabled")
            else:
                b.config(state="disabled" if busy else "normal")

    def stop_task(self):
        if self.stop_event is not None:
            self.stop_event.set()

    def draw_board(self, n):
        self.canvas.delete("all")
        self.cells = {}
        size = 600 // n

        for i in range(n):
            for j in range(n):
                x1 = j*size
                y1 = i*size
                x2 = x1+size
                y2 = y1+size

                color = "white" if (i+j)%2==0 else "gray"
                rect = self.canvas.create_rectangle(x1,y1,x2,y2,fill=color)

                text = self.canvas.create_text(x1+size/2, y1+size/2, text="")

                self.cells[(i,j)] = (rect,text)

    def animate(self, path, n):
        size = 600 // n
        for step,(x,y) in enumerate(path):
            rect,text = self.cells[(x,y)]
            self.canvas.itemconfig(rect, fill="lightgreen")
            self.canvas.itemconfig(text, text=str(step+1))
            if step > 0:  
                px, py = path[step-1]
                self.canvas.create_line(py*size+size/2, px*size+size/2,
                                        y*size+size/2, x*size+size/2,
                                        fill="blue", width=2)
                self.canvas.tag_raise(text)
            self.root.update()
            time.sleep(self.speed.get())

    def get_size(self):
        try:
            n = self.size.get()
        except tk.TclError:
            messagebox.showerror("Error", "Board size must be a whole number")
            return None
        if n < 1 or n > 40:
            messagebox.showerror("Error", "Board size must be between 1 and 40")
            return None
        if n in (2, 3, 4):
            messagebox.showinfo("No tour", f"No knight's tour exists on a {n}x{n} board")
            return None
        return n

    def start(self):
        n = self.get_size()
        if n is None:
            return
        self.draw_board(n)

        start = time.time()

        if self.algorithm.get() == "Backtracking":
            path = solve_knight(n)
        elif self.algorithm.get() == "Genetic":
            path = genetic_solve(n)
        else:
            path = memetic_solve(n)

        elapsed = time.time() - start
        coverage = len(path)

        self.animate(path, n)

        self.info.config(
            text=f"Time: {elapsed:.2f}s | Coverage: {coverage}/{n*n}"
        )

    def compare(self):
        n = self.get_size()
        if n is None:
            return
        self.draw_board(n)  

        t1 = time.time()
        p1 = solve_knight(n)
        t1 = time.time() - t1

        t2 = time.time()
        p2 = genetic_solve(n)
        t2 = time.time() - t2

        t3 = time.time()
        p3 = memetic_solve(n)
        t3 = time.time() - t3

        self.info.config(
            text=f"Backtracking: {len(p1)}/{n*n} in {t1:.2f}s | "
                 f"Genetic: {len(p2)}/{n*n} in {t2:.2f}s | "
                 f"Memetic: {len(p3)}/{n*n} in {t3:.2f}s"
        )
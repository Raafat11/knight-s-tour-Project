# Knight's Tour Problem Solver

Solves the Knight's Tour on an n x n board with three approaches, and compares them in a desktop GUI.

Course project: AI310 / CS361 Artificial Intelligence, Project 13 (Fall 2026-2027), Faculty of Computing & Artificial Intelligence, Capital University.

## Algorithms

| Algorithm | Summary |
|---|---|
| Backtracking | Starts at (0, 0) and orders moves with Warnsdorff's rule |
| Genetic Algorithm (GA) | A chromosome is a legal path; population 120, up to 800 generations |
| Memetic Algorithm (MA) | GA plus hill-climbing local search; population 60, up to 400 generations |

## Requirements

- Python 3.8 or newer (tested with 3.12)
- Tkinter (on Ubuntu: `sudo apt install python3-tk`)
- No third-party packages

## Run

From the project folder (the one that contains `main.py`):

```bash
python main.py
```

## Usage

1. Enter the board size: 1 to 40, except 2, 3 and 4 (no tour exists).
2. Choose the algorithm and set the animation speed (0.01 = fast, 1.0 = slow).
3. Press **Start** to solve and watch the tour, or **Compare** to run all three on the same board.

The Solver tab does not respond while it is computing or animating.

### Analysis tabs

- **GA / MA Plots:** best and average path length per generation.
- **Compare:** success rate, time and tour validity for the three algorithms.
- **Design Choices:** effect of selection, crossover, mutation, population size, elitism and local search.

Tick **Unguided** to turn off Warnsdorff's rule in the GA and MA.

## Project structure

```
main.py                    Starts the application
gui/
  app.py                   Input, validation, board drawing, animation
  experiments.py           Configurable GA/MA loop and tour checker
  analysis.py              Analysis tabs
  charts.py                Charts drawn on a Tkinter Canvas
algorithms/
  backtracking.py          Backtracking with Warnsdorff's rule
  genetic.py               Genetic Algorithm and helper functions
  memetic.py               Local search and Memetic Algorithm
```

## Results (default mode, n = 5 to 40)

| Algorithm | Solved | Average time per board size |
|---|---|---|
| Backtracking | every tested size | up to 0.011 s |
| GA | 160 / 160 runs | 0.01 to 0.39 s |
| MA | 158 / 160 runs | 0.01 to 0.45 s |

GA and MA times are for solved runs. Measured on one CPU core; times differ between computers.

---

## بالعربي

البرنامج بيحل مسألة **Knight's Tour** (الحصان يزور كل مربع في الرقعة مرة واحدة) بتلات طرق: Backtracking وGenetic Algorithm وMemetic Algorithm، وبيقارن بينهم.

**التشغيل:** افتح الـ terminal في فولدر المشروع واكتب `python main.py`. محتاج Python 3.8 أو أحدث ومعاه Tkinter، ومفيش مكتبات خارجية.

**الاستخدام:** اكتب حجم الرقعة (من 1 لـ 40 ما عدا 2 و3 و4)، اختار الخوارزمية، ودوس **Start**، أو **Compare** عشان تقارن التلاتة.

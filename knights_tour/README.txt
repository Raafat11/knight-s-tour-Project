Knight's Tour Solver - Backtracking / Genetic Algorithm / Memetic Algorithm

Run the application (from this folder):   python main.py       (needs Python 3.8+ with tkinter)

main.py                       starts the GUI
gui/app.py                    Tkinter interface, tab "Solver" (board size, algorithm, speed, Start, Compare)
gui/analysis.py               tabs "GA / MA Plots", "Compare", "Design Choices" (run in a background thread)
gui/experiments.py            configurable GA/MA loop with the alternative selection / crossover / mutation /
                              survivor selection / local search + tour checker (used by the tabs)
gui/charts.py                 line and bar charts drawn on a tkinter Canvas (no matplotlib needed)
algorithms/backtracking.py    Backtracking + Warnsdorff
algorithms/genetic.py         Genetic Algorithm (GUIDED = True/False switch, used by the "Unguided" check box)
algorithms/memetic.py         Local search + Memetic Algorithm

Tabs
  Solver          solve and animate one board (Backtracking / Genetic / Memetic), Compare = quick text comparison
  GA / MA Plots   separate GA and MA plots of the best path and the population average per generation
  Compare         Backtracking vs GA vs MA: table + bar charts, every tour is re-checked for validity
  Design Choices  effect of parent selection, crossover, mutation, population size, elitism / survivors and
                  local search (one choice at a time): table + bar chart

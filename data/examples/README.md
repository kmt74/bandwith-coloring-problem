# Example instances

Six handwritten instances cover empty/edgeless graphs, a weighted edge, a path,
a triangle and disconnected components. Each JSON stores `known_optimum` for
correctness checks; it is never passed to the solver as a bound or proof.
The empty graph has objective 0; a nonempty edgeless graph has objective 1.

These are smoke tests, not the large benchmark dataset. Run:

```powershell
.venv/Scripts/python.exe scripts/run_benchmark.py --data data/examples --methods cp-sat --time-limit 5 --output results/raw/examples.jsonl
```

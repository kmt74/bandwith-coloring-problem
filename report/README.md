# Scientific report

The current experiment compares **9 SAT + 4 CP/MIP configurations** on
**33 GEOM graphs**. SAT uses pairwise/order/hybrid with repeated descending,
incremental descending and incremental binary.

- [Experiment protocol](experiment_protocol.md): settings and reproducible commands.
- [Model details](model_details.md): SAT, CP and assignment MIP formulations.
- [Result index](../results/README.md): four verified 429-run experiments and provenance.
- [Combined report](../results/diagnostics/coursework-comparison-report.md): all four measured runs, with 132 quality results per method.
- [Dataset index](../data/README.md): current GEOM data and source checksums.

Run `scripts/run_coursework_13.py` for the full selected matrix. Four
experiments are stored separately, with 429 selected results each and
seeds **47, 74, 47, 36** (three distinct seeds). All 1,188 selected SAT
results use MiniSat22. Four, two, six and four jobs in the respective
experiments were recovered on Linux after native crashes. Per-experiment
Windows runtime reports use 29, 31, 28 and 29 graphs. The combined report
uses their common **26-graph cohort**, with 104 timing results per method.
Quality summaries retain all 132 results per method. Consult the
[four-experiment audit](../results/diagnostics/four-experiments-audit.json)
for source checksums, retained recovery history and standby checks.

The older [SAT expansion proposal](sat_expansion_plan.md) describes an
exploratory matrix, not the current selection. Historical short checks
are separate from the full experiments. Include the repository
and raw JSONL in Data Availability when preparing the paper.

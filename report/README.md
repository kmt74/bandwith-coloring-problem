# Scientific report

The current experiment compares **9 SAT + 4 CP/MIP configurations** on
**33 GEOM graphs**. SAT uses pairwise/order/hybrid with repeated descending,
incremental descending and incremental binary.

- [Experiment protocol](experiment_protocol.md): settings and reproducible commands.
- [Model details](model_details.md): SAT, CP and assignment MIP formulations.
- [Result index](../results/README.md): three verified 429-run experiments and provenance.
- [Combined report](../results/diagnostics/coursework-comparison-report.md): all three measured runs, with 99 quality results per method.
- [Dataset index](../data/README.md): current GEOM data and source checksums.

Run `scripts/run_coursework_13.py` for the full selected matrix. Three
measured experiments are stored separately, with 429 selected results
each and seeds **47, 74, 47**. These are two distinct seeds, not three.
All 891 selected SAT results use MiniSat22. Four, two and six jobs in the
respective experiments were measured on Linux after native crashes.
Exclude the affected graphs from every method for paired Windows runtime
comparisons. The per-experiment reports use 29, 31 and 28 graphs; the
combined report uses their common **28-graph cohort** in every experiment.

The older [SAT expansion proposal](sat_expansion_plan.md) describes an
exploratory matrix, not the current selection. Historical short checks
are separate from the full experiments. Include the repository
and raw JSONL in Data Availability when preparing the paper.

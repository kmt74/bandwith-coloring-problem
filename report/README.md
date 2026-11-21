# Scientific report

The current experiment compares **9 SAT + 4 CP/MIP configurations** on
**33 GEOM graphs**. SAT uses pairwise/order/hybrid with repeated descending,
incremental descending and incremental binary.

- [Experiment protocol](experiment_protocol.md): settings and reproducible commands.
- [Model details](model_details.md): SAT, CP and assignment MIP formulations.
- [Result index](../results/README.md): the verified 429-run experiment and provenance.
- [Dataset index](../data/README.md): current GEOM data and source checksums.

Run `scripts/run_coursework_13.py` for the full selected matrix. All 297
selected SAT results use MiniSat22. Four recovered jobs were measured on
Linux; exclude those graphs from every method for the paired Windows
runtime comparison, as documented in the generated report.

The older [SAT expansion proposal](sat_expansion_plan.md) describes an
exploratory matrix, not the current selection. Historical short checks
are separate from the full 429-run experiment. Include the repository
and raw JSONL in Data Availability when preparing the paper.

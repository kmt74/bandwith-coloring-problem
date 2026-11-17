# Scientific report

Data provenance, the reproducible experiment protocol and the scope of the
full eight-configuration integration run are documented in
[experiment_protocol.md](experiment_protocol.md).

The current matrix contains **16 SAT + 4 CP/MIP configurations**. The
implementation plan and method IDs are in [sat_expansion_plan.md](sat_expansion_plan.md).
The historical 264-run dataset covers the original eight configurations only.

The Vietnamese [dataset assessment and expansion summary](tom_tat_de_xuat_dataset_BCP.docx)
describes the existing GEOM dataset, suggested sources and the proposed import
and generation workflow. The later [dataset expansion report](mo_rong_dataset_BCP.docx)
describes the expansion work. The current curated dataset contains **52 graphs**
(33 GEOM + 5 MS-CAP + 14 random), reduced from the earlier 107-graph collection;
see [the dataset index](../data/README.md). This does not imply a completed
long-run experiment on all 52 graphs.

The implemented SAT, CP and shared assignment MIP models are explained in
[model_details.md](model_details.md). Raw JSONL and generated CSVs are tracked
under `results/`; see [the result index](../results/README.md) to select the
verified dataset. `scripts/run_all.py` produces both automatically and defaults
to all current benchmark collections. Use `--dry-run` to inspect the selection.

These files document the executable experiment and model definitions. The
course paper can use them as source material; its required template, figures
and final long-run experiment design are separate from the short integration
checks recorded here. Include the repository and raw results in Data
Availability when preparing that paper.

# Versioning

SparkChonk versions identify the package and the Atlas commit and tree
recorded in [the engine pin](../install/atlas-source.json). Run
`./start.sh --version` for the checkout and `./start.sh status` for the
local process. A tag identifies the tested launcher, flags, weight
manifest and graphics. Benchmark receipts published after a tag live
on `main` under `results/<version>/` and identify the measured revision.

The installer stops if the engine directory contains modifications or a
different revision, and `serve`, `ask` and the benchmarks refuse an engine
that was not built for this checkout. To upgrade, stop the running server
and choose an empty absolute `ATLAS_SOURCE` path for the new engine. Reuse
the existing `MODEL_ROOT` or set `SPARKCHONK_WEIGHTS` to the checkpoint
directory.
Use `./start.sh verify` to check all eight files without downloading.

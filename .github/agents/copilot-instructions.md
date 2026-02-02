# main Development Guidelines

Auto-generated from all feature plans. Last updated: 2026-02-01

## Active Technologies
- Python 3.10 + NumPy, SciPy, Pandas, PyYAML, CVXPY, HiGHS, pytest (001-nyk-adms-model)
- YAML/CSV 文件 (001-nyk-adms-model)
- Python 3.10 (conda `mcm` 环境) + numpy>=1.24, scipy>=1.10, pandas>=2.0, cvxpy>=1.4, highspy>=1.5 (002-formula-alignment-fix)
- CSV 文件 (data/)、YAML 配置 (src/data/config/) (002-formula-alignment-fix)
- Python 3.10 + numpy, scipy, pandas, pyyaml, cvxpy, highspy (003-player-acquisition-strategy)
- CSV/JSON 文件 (003-player-acquisition-strategy)
- Python 3.10+ + numpy, pandas, scipy (005-media-strategy-opt)
- N/A (In-memory simulation state) (005-media-strategy-opt)

- Python 3.10+ + NumPy, SciPy, Pandas, CVXPY, HiGHS (001-nyk-adms-model)

## Project Structure

```text
src/
tests/
```

## Commands

cd src; pytest; ruff check .

## Code Style

Python 3.10+: Follow standard conventions

## Recent Changes
- 005-media-strategy-opt: Added Python 3.10+ + numpy, pandas, scipy
- 003-player-acquisition-strategy: Added Python 3.10 + numpy, scipy, pandas, pyyaml, cvxpy, highspy
- 002-formula-alignment-fix: Added Python 3.10 (conda `mcm` 环境) + numpy>=1.24, scipy>=1.10, pandas>=2.0, cvxpy>=1.4, highspy>=1.5


<!-- MANUAL ADDITIONS START -->
<!-- MANUAL ADDITIONS END -->

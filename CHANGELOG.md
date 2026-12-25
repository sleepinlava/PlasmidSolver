# PlasmidSolver changelog

[Project home](README.md) · [Project board](docs/development/project.md) · [简体中文](CHANGELOG.zh-CN.md)

## 1.0.0 · 2026-12-25

First public release from a clean source tree. See the [release checklist](docs/development/project.md) for verification scope.

### Project rename

AutoPlasm is now **PlasmidSolver**. Nextflow's `manifest.name` changes from
`autoplasm-nextflow` to `PlasmidSolver`. The main workflow entry point and parameters, user-supplied
`project_name`, output filenames and table columns stay the same. Report titles use the new name.

| Existing usage | Migration |
| --- | --- |
| Local Docker task images | The four local tags change from `autoplasm-` to `plasmidsolver-`. Refresh the launcher. Apply the [new tags](containers/README.md#local-image-migration) to matching task images or rebuild them. GHCR paths stay the same |
| Project Conda environments | Newly named environments use `plasmidsolver-*`. Existing environments retain their names. Check the actual name when activating manually |
| Test environment variables | Replace `AUTOPLASM_*` with `PLASMIDSOLVER_*`. For existing environments, source [tests/nf-test/env.sh](tests/nf-test/env.sh) in Bash before starting tests. The Nextflow test profile still accepts `AUTOPLASM_TEST_DATA`, preferring the new value |
| Hard-coded repository paths | `modules/binning/recycler_align.yml` moved to [envs/recycler_align.yml](envs/recycler_align.yml). `envs/plasx-anvio.yml` became [envs/plasx_anvio.yml](envs/plasx_anvio.yml). |

### Public package and private settings

- `main.nf` is the public entry point. Only workflow helpers and runtime dependencies are distributed in `bin/`.
- Independent batch summaries, calibration, infrastructure monitoring and historical audit utilities remain private. See [reviewing batches](docs/guides/batches.md) for checking existing reports.
- Benchmarks, private test fixtures and run records are excluded. Run the [privacy check](docs/development/repository.md#publication-scope) before sharing a checkout.

### Before upgrading

Retiring PlasMAAG affects older configurations and scripts that read batch summaries.

| If you use | Upgrade action |
| --- | --- |
| A configuration that selects PlasMAAG | Remove `plasmaag` from [`plasmid_binning_tools`](docs/reference/parameters.md#other-analyses) to avoid an error before task submission |
| Scripts that rely on old summaries | Ignore historical PlasMAAG files when [reviewing batches](docs/guides/batches.md#verify-the-summary). Expect only MOB-recon in `binning_summary.tsv`. Retire dependencies on `plasmaag_*` columns, `plasmaag_per_sample.tsv` and `plasmaag_overlap_summary.json` |
| The workflow bundled in the launcher | Update or rebuild [`runner`](containers/README.md). When upgrading past the rename, check the task image tags above too |

### Other recent changes

- **2026-12-24**　The [report gallery](docs/guides/figures.md) supports viewing and downloading figures. The [Docker workflow](containers/README.md#ci-and-releases) can publish tested images to GHCR.
- **2026-12-14**　[Candidate selection](docs/reference/parameters.md#candidate-selection) now defaults to the tiered method. Check the recorded method before comparing results across versions.

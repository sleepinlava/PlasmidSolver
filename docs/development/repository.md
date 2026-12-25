# PlasmidSolver source layout and naming

[Developer guide](README.md) · [Contributing](../../CONTRIBUTING.md) · [Migration notes](../../CHANGELOG.md) · [简体中文](repository.zh-CN.md)

Use **PlasmidSolver** for the project, report titles and Nextflow's `manifest.name`.
Use `plasmidsolver-` for package names, task images and project-owned Conda
environments, and `PLASMIDSOLVER_` for test environment variables.
The user-supplied `project_name` identifies an analysis and retains its own value.

## Where files belong

| Purpose | Location and name | Examples |
| --- | --- | --- |
| Public entry points and main configuration | Keep launchers, project metadata, build files and community guides at the root | [main.nf](../../main.nf), [nextflow.config](../../nextflow.config) |
| Orchestration | `subworkflows/<responsibility>.nf` | [cross_sample.nf](../../subworkflows/cross_sample.nf) |
| Project processes | `modules/<area>/<responsibility>.nf` under the relevant existing area | [report.nf](../../modules/cross_sample/report.nf) |
| Shared logic and task scripts | Nextflow functions and Groovy classes in `lib/`, standalone task scripts in `bin/` | [report_events.nf](../../lib/report_events.nf), [generate_report.R](../../bin/generate_report.R) |
| Configuration, environments and images | Runtime configuration in `conf/`, project environments and locks in `envs/`, task images in `containers/` | [test.config](../../conf/test.config), [r_analysis.yml](../../envs/r_analysis.yml), [Dockerfile.r-analysis](../../containers/Dockerfile.r-analysis) |
| Templates, examples and guides | Packaged templates in `assets/`, public examples in `examples/`, guides in `docs/` | [Report template](../../assets/plasmid_report.Rmd), [example gallery](../../examples/statistical_figures/README.md) |
| Verification and benchmarks | Drivers in `tests/`, test workflows in `tests/nextflow/`, tiered suites in `tests/nf-test/`, private benchmarks in the ignored `benchmark/` directory | [Report tests](../../tests/test_generate_report.py), [test levels](../../tests/nf-test/README.md) |

Keep only workflow helpers and their runtime dependencies in `bin/`. Standalone utilities, operational scripts, historical replays and original records stay private.
When adding a helper, update the [Docker allowlist](../../.dockerignore). The layout test compares it with the workflow references.

## Publication scope

Keep real inputs, sample accessions, group assignments, individual results and raw logs private.
Keep mapping files in restricted storage. Use synthetic labels for examples and create releases from a reviewed, isolated checkout.

```bash
python3 -B tools/check_repository_privacy.py
python3 -B tools/check_repository_privacy.py --staged
```

The first command checks current files and non-ignored additions. The second reads staged bytes.
Enable the [pre-commit check](../../.githooks/pre-commit) with `git config --local core.hooksPath .githooks`
or add the second command to existing hooks. Review file lists and example data manually.
Create archives from the reviewed Git tree only. Report exposures privately using redacted locations
and categories. Follow [GitHub's guidance](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository) to assess historical copies.

## Naming

- Use lowercase words separated by underscores for Python, R, shell, Perl and Nextflow source files, such as `plot_report.py`. Choose a verb and object for scripts. Keep extensions such as `.R` and `.sh`.
- Use `snake_case` for Python functions and variables, `UpperCamelCase` for classes and `UPPER_SNAKE_CASE` for constants. Name Groovy files after their class, as in [ResourceIdentity.groovy](../../lib/ResourceIdentity.groovy).
- Use `UPPER_SNAKE_CASE` for named Nextflow workflows and processes and `snake_case` for parameters. Give script inputs descriptive names such as `prepare_prodigal_inputs_script`. Check `stageAs` and adapter metadata when renaming an input.
- Use `test_<subject>.py` for tests and `run_<scenario>.py` for standalone drivers. Follow existing nf-test conventions such as `nodes-<area>-<tool>.nf.test`.
- Use underscores in environment filenames and hyphens in environment names. For example, `r_analysis.yml` defines `plasmidsolver-r-analysis`. Preserve upstream names and existing lock filenames.
- Use lowercase words and hyphens for documentation pages. Add `.zh-CN` for the Chinese edition. Keep conventional entry points such as `README.md`.

## Moving or renaming files

1. Find callers, tests, environment references, both documentation editions, the [Docker build context](../../.dockerignore) and [Bake targets](../../docker-bake.hcl).
2. Identify public interfaces. Keep entry points, parameters, output paths and column names stable. Document necessary migrations in the [changelog](../../CHANGELOG.md).
3. Preserve the upstream layout of [nf-core modules](../../modules/nf-core/) and check their origins in [modules.json](../../modules.json). Limit edits to project adaptations and retain licenses and historical snapshots.
4. From the repository root run `python3 -B tests/test_repository_layout.py -v`, then choose [tests for the affected area](../../CONTRIBUTING.md#submit-and-review).

The [repository check](../../.github/workflows/repository.yml) runs on pull requests,
pushes to `main` and manual dispatch. It checks key source locations, project
identity, privacy, environment references, Docker inputs and local image tags.
Docker repeats the privacy and layout checks before building. CI runs after a push,
so review changes locally before committing.

The language and review conventions draw on Google's guides for
[Python](https://google.github.io/styleguide/pyguide.html),
[shell](https://google.github.io/styleguide/shellguide.html),
[documentation filenames](https://developers.google.com/style/filenames) and
[code review](https://google.github.io/eng-practices/review/reviewer/looking-for.html).
Directory, Nextflow and test conventions reflect this project's runtime and packaging.

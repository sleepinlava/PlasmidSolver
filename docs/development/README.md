# Developer guide

[Documentation](../README.md) / Development · [简体中文](README.zh-CN.md)

[Project plan and board](project.md) · [Source layout and naming](repository.md) · [Contributing and review](../../CONTRIBUTING.md) · [Changelog](../../CHANGELOG.md)

The public workflow starts at [main.nf](../../main.nf). To trace a result,
follow the selected platform through its subworkflow to the process that
writes the file. Some processes define publication paths in [conf](../../conf/)
instead of the module itself.

## Repository layout

| To find | Start with |
| --- | --- |
| Parameter defaults and execution profiles | [nextflow.config](../../nextflow.config) |
| Platform selection and samplesheet checks | [main.nf](../../main.nf) and [sample ID validation](../../subworkflows/sample_id_validation.nf) |
| How tools exchange inputs and outputs | [Platform workflows](../guides/workflow.md#platform-differences) and [subworkflows](../../subworkflows/) |
| Process definitions and command lines | [Project modules](../../modules/), [vendored nf-core modules](../../modules/nf-core/) and [process configuration](../../conf/) |
| Shared functions and scripts | [lib](../../lib/) and [bin](../../bin/) |
| Input examples and report templates | [assets](../../assets/) |
| Statistical plots and labels | [Gallery renderer](../../bin/plot_report.py), [single-table renderer](../../bin/plot_table.py) and [Matplotlib style](../../assets/plasmidsolver.mplstyle) |
| Image definitions and build targets | [Launcher](../../Dockerfile), [task images](../../containers/) and [Docker Bake](../../docker-bake.hcl) |
| Regression tests and fixtures | [tests](../../tests/) |

For example, to trace a count in `report/report.html`, start at the
[report template](../../assets/plasmid_report.Rmd). The [report script](../../bin/generate_report.R)
writes the summary data. The [report process](../../modules/cross_sample/report.nf)
assembles its inputs from [workflow records](../../lib/report_events.nf).
Use the manifest to identify the inputs to a particular report. A directory
listing can include files from earlier runs.

## Trace a figure

The [cohort workflow](../../subworkflows/cross_sample.nf) selects numerical
outputs for plotting. [Report events](../../lib/report_events.nf) attach
those files to specific producer and output names. The renderer matches
these names in `CHANNELS` and reads the staged `files` entries.

For example, `STATISTICS_INPUTS` supplies `plasmids` for the `abundance`
plots. To trace a missing paired plot, check that record in
`report/report_inputs.json`, then check `notes` in `report/figures/index.json`.
The [figure reference](../reference/figures.md) maps the standalone CLI
arguments to their source tables.

## Check software versions

- [modules.json](../../modules.json) records upstream revisions for vendored modules. Each module declares its software separately. For example, the [fastp environment](../../modules/nf-core/fastp/environment.yml) pins fastp 1.3.6, and the [process](../../modules/nf-core/fastp/main.nf) declares its container.
- [envs](../../envs/) contains project environments and selected lock files. A version range such as `r-base>=4.3` in [r_analysis.yml](../../envs/r_analysis.yml) permits more than one installed version. [containers](../../containers/) contains selected image definitions.
- For a completed run, check `report/methods.md` and the runtime records in `report/report_data.json`. Record the checkout revision and the versions of separately supplied resources alongside the report.

## Run focused tests

Run the three suites below from the repository root. They use local fixtures.
The report tests need `Rscript`, `jsonlite` and `digest`. The plotting tests
need Python 3.10+, NumPy, SciPy, Matplotlib and Pillow.

```bash
python3 -B -m unittest discover -s tests -p test_statistics_input_validation.py
python3 -B -m unittest discover -s tests -p test_generate_report.py
python3 -B -m unittest discover -s tests -p test_report_plots.py
```

With Nextflow and the [report environment](../../envs/r_analysis.yml) on
your path, run the integration check in a new work directory.

```bash
python3 -B tests/run_report_inputs.py --work-dir results/report-check
```

The [test harness](../../tests/run_report_inputs.py) checks late inputs,
cache reuse, changed inputs, disabled plotting and a deliberate upstream
failure. The final case passes when the upstream task fails and no report
is published. See `results/report-check/run.json` for the recorded cases.

For broader coverage, see the [mock workflow tests](../../tests/mock_e2e/README.md)
and [nf-test suites](../../tests/nf-test/README.md). Mock tools check workflow
behavior. Claims about native execution or accuracy need separate evidence.

## Docker checks and releases

The [Docker workflow](../../.github/workflows/docker.yml) builds five Linux
AMD64 images. The [smoke test](../../tests/docker/smoke.sh) checks packaging,
the profile and task dependencies. The [report test](../../tests/docker/report.sh)
runs the Nextflow report with controlled input and checks the task image,
report files and sample plot. See [CI and releases](../../containers/README.md#ci-and-releases)
for the publication rules and local image tags.

## Release and rollback

Only a matching stable version tag in a public repository triggers image
publication after successful checks. Pull requests and manual runs only test
the images. Branch pushes cannot update `latest`. The [Docker workflow](../../.github/workflows/docker.yml)
leaves GitHub Release creation to the release owner. Track the decision and
outcome with this checklist.

1. **Before merging**, check scope, breaking changes, [changelog](../../CHANGELOG.md) entries in both languages and migration advice. Record the previous working commit, image digests and matching configuration version.
2. **Before choosing a version**, compare the candidate commit, [manifest](../../nextflow.config), proposed tag and relevant test evidence. List gaps and residual risks. For a deferral, record the reason and conditions for reconsideration.
3. **After a push**, verify the actual commit, Actions run and publication step. Record each image digest. For a successful versioned release, update the changelog with the version, date and upgrade notes. Record GitHub Release creation separately.
4. **For recovery**, pause rollout if outputs are incorrect, images are unavailable or compatibility breaks unexpectedly. Alert affected users promptly. Preserve existing tags and results. Check the last verified commit with its matching images and configuration in a separate directory and update users after confirming recovery.

Attach a short record to the work item. Summarize private evidence without exposing it.

> Date and owner · Release or deferral and rationale · Scope and commit · Version and tag · Verification links and gaps · Image digests · Recovery target and result · Follow-ups

For incidents affecting users, document impact, detection, response timeline,
recovery evidence and contributing conditions. Focus on process improvements.
Link each preventive action to the [board](project.md) with an owner, review
date and completion criteria. This adapts Google SRE's [release engineering](https://sre.google/sre-book/release-engineering/)
and [blameless postmortem](https://sre.google/sre-book/postmortem-culture/) practices.

## Update the documentation

Keep the [English](../README.md) and [Chinese](../README.zh-CN.md) entries
in sync. When a default changes, check the [resource template](../getting-started/resources.example.config)
and [parameter reference](../reference/parameters.md). When a process changes
its published files, check the [output reference](../reference/outputs.md).

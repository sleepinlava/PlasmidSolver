# Installation and configuration

[Documentation](../README.md) / Getting started · [简体中文](installation.zh-CN.md)

PlasmidSolver runs from a checkout of this repository. The examples use Conda
and assume that you run commands from the directory containing
[`main.nf`](../../main.nf) and [`nextflow.config`](../../nextflow.config).

## Check the runtime

Follow the [Nextflow installation guide](https://docs.seqera.io/nextflow/install)
to install Nextflow and a compatible Java runtime. Previous project checks
used Nextflow 26.10.0 with Java 21. Check your own versions and load the
project settings.

```bash
java -version
nextflow -version
nextflow config -profile conda -flat .
```

With the repository defaults, look for these lines in the output.

```text
params.platform = 'illumina'
params.report_plots = true
params.plasmid_detection_tools = ['genomad', 'plasme', 'plasx', 'platon']
params.consensus_method = 'tiered'
params.plasmid_binning_tools = []
conda.enabled = true
```

This check only reads configuration. It does not install tools, open any
databases or validate a samplesheet.

## Choose an execution profile

| Profile | What to prepare |
| --- | --- |
| `conda` or `mamba` | Install the corresponding package manager. Nextflow uses the environment files in [envs](../../envs/) and [nf-core modules](../../modules/nf-core/). |
| `docker` | Prepare the [project images](#docker) and a Docker runtime for the task containers. |
| `podman` or `singularity` | Check each module's runtime and image declarations. Docker-specific profile overrides apply only to `docker`. |

A profile selects a software environment. The platform determines which
programs run. POD5 input requires `dorado` on the task's `PATH`.
The default hybrid assembler requires a separate installation of `OPERA-MS.pl`.
The [HiFi assembly module](../../modules/assembly/hifiasm_meta.nf) declares a
Conda environment only.

The [test profile](../../conf/test.config) uses separate fixtures and changes
the tool selection. Use the regular execution profiles for your own inputs.

## Docker

The [Docker guide](../../containers/README.md) covers the five local image
tags, build commands and verification on Linux x86-64. If you have older images,
review the [local tag changes](../../containers/README.md#local-image-migration). Choose where to run Nextflow.

- **On the host**, use the installed Nextflow with `-profile docker`. Check the resolved settings from the repository root.
- **In the launcher**, `plasmidsolver:local` provides Nextflow, Java, the checkout and a Docker client. Its default command prints the configuration. For a run, follow the [mount instructions](../../containers/README.md#running-the-pipeline) so task containers can access the same paths.

```bash
nextflow config -profile docker -flat .
```

Look for `docker.enabled = true`. The Docker profile assigns
`plasmidsolver-plasx-anvio:latest` to `PLASX_ANNOTATE` and `plasmidsolver-plasx:latest`
to `PLASX`. Configuration output shows the requested images even if they
have yet to be built. If you run the workflow bundled in an older launcher,
[refresh the runner](../../containers/README.md) to pick up the removal of PlasMAAG.
If you built images before [report figures](../guides/figures.md)
were introduced, refresh the `runner` and `r-analysis` targets.

## Configure local resources

The repository supplies workflow code and environment definitions. Prepare the
databases, models and source directories separately. Copy the
[resource template](resources.example.config) once and edit the copy.

```bash
cp -i docs/getting-started/resources.example.config resources.config
```

Replace the example paths with absolute paths accessible to the tasks.
The following groups cover the default tool selection.

| Used by | Keys in `resources.config` |
| --- | --- |
| geNomad and Platon | `genomad_db`, `platon_db` |
| PLASMe | `plasme_db` and the source directory `plasme_dir` |
| PlasX | Source directories `plasx_anvio_source`, `plasx_source` and data directories `plasx_cog_db`, `plasx_pfam_db`, `plasx_profiles`. Set `plasx_model` to the coefficient **file**. |
| Typing and annotation | `mob_suite_db`, `bakta_db` and the prepared version directory `amrfinderplus_db` |
| Community profiling | `metaphlan_db` for read inputs. You can omit it for `assembly`. |

Check that the resolved paths match your edits.

```bash
nextflow -c resources.config config -profile conda -flat .
```

If a path still starts with an example prefix such as `/src/`, check which
configuration file you loaded. [Startup validation](../../main.nf) also checks
required settings and selected file types when you launch the workflow.

**Next** · [Prepare a samplesheet and run PlasmidSolver](quickstart.md)

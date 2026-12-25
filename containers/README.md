# Docker builds and verification

[简体中文](README.zh-CN.md) · [Project](../README.md) · [GitHub Actions](../.github/workflows/docker.yml)

Run these commands from the repository root on Linux x86-64 with Docker Engine,
Buildx, Git and Python 3. The [Bake definition](../docker-bake.hcl) targets
`linux/amd64` to match the Linux 64-bit dependency locks.

```bash
docker buildx bake --load
tests/docker/smoke.sh
tests/docker/report.sh
```

| Bake target | Local image | Provides |
| --- | --- | --- |
| `runner` | `plasmidsolver:local` | Workflow source, Nextflow 26.10.0, Java and Docker CLI |
| `r-analysis` | `plasmidsolver-r-analysis:latest` | R analyses, HTML reporting and Python statistical figures |
| `plasme` | `plasmidsolver-plasme:1.1` | PLASMe CPU environment |
| `plasx-anvio` | `plasmidsolver-plasx-anvio:latest` | PlasX annotation environment |
| `plasx` | `plasmidsolver-plasx:latest` | PlasX prediction environment |

To check just the packaged pipeline, run `docker build -t plasmidsolver:local .`
and `docker run --rm plasmidsolver:local`. The default command prints the bundled
Docker configuration. Rebuild individual targets with commands such as
`docker buildx bake --load r-analysis`.

## Local image migration

The launcher keeps the tag `plasmidsolver:local`. Update or rebuild it to include
the new configuration. The four local task tags now start with `plasmidsolver-`
and retain their version suffixes. If the image versions match, use
`docker tag <old-local-tag> <new-tag-from-table>` to keep both aliases.
Otherwise build the images above or use the [GHCR instructions](#ci-and-releases).

The smoke test checks the project name and verifies that the launcher includes
no [retired PlasMAAG](../docs/reference/parameters.md#other-analyses) files or settings. To test a launcher
with a different tag, set `RUNNER_IMAGE` for both test scripts.

## Running the pipeline

With Nextflow installed, use `nextflow run . -profile docker` with your analysis
arguments. Alternatively, use the launcher to run the current checkout as shown
below. Prepare your samplesheet and `resources.config` first. The example assumes
all inputs, resources and work directories are inside the checkout. Add a
same-path mount for each external directory, e.g. `-v /data:/data:ro`. The host
Docker daemon starts the task containers, so the host and launcher must see the
same absolute paths for the code, scripts, inputs and work directories.

```bash
docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp \
  --group-add "$(stat -c %g /var/run/docker.sock)" \
  -v /var/run/docker.sock:/var/run/docker.sock -v "$PWD:$PWD" -w "$PWD" \
  plasmidsolver:local run . -profile docker -c resources.config \
  --platform illumina --samplesheet samples.tsv --outdir results/run1
```

Use the Docker socket only with trusted code and images. It grants control over
the host's containers. The report test also mounts this socket. Nextflow pulls
additional public task images as needed. Supply databases, models, tool sources
and samples separately. Steps without a container declaration, including Dorado,
OPERA-MS, hifiasm_meta and the optional gplas2 branch, still require a separate runtime.

## CI and releases

Each pull request, `v*` tag push and manual run builds and checks the
images. Smoke tests verify the packaged files, Docker profile, missing-samplesheet
error and task dependencies. The report test runs the real Nextflow `REPORT` task
on controlled inputs, then checks its container and HTML, Markdown and JSON
outputs. CI requires no analysis databases. Full sample runs and biological
accuracy are outside these checks.

Only a public repository push of a `vMAJOR.MINOR.PATCH` tag matching the manifest
can publish tested images. Grant the repository's Actions workflow write access
to all five packages. The launcher is `ghcr.io/sleepinlava/plasmidsolver`.
Task images append `-<Bake target>` to that name. Once all five version tags
have been pushed, the workflow publishes `sha-<full commit hash>` and `latest`.
If publication fails, the workflow keeps the tested images that failed to push
as a one-day artifact. Check package access and digests before retrying.
Use a verified digest for reproducible downloads. Retag the images with the
local names in the table. For example, to use the current PLASMe image, run

```bash
docker pull ghcr.io/sleepinlava/plasmidsolver-plasme:latest
docker tag ghcr.io/sleepinlava/plasmidsolver-plasme:latest plasmidsolver-plasme:1.1
```

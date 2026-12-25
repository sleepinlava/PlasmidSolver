# The launcher contains Nextflow and the Docker CLI. Tools run as separate
# Nextflow task containers, with the checkout mounted at the host path.
FROM docker.io/library/docker:29-cli@sha256:61fb9836f5a6413aaf22ca93313c6084e1ce054a9ca65d199540a3e689ec3ace AS cli
FROM docker.io/nextflow/nextflow:26.10.0@sha256:ff3924cd6aff699e4c41684059fc756da24d258d739cfca12d320d4ea97eafa7
WORKDIR /opt/plasmidsolver
# Replace the bundled 19.03 client for current Docker daemons.
COPY --from=cli /usr/local/bin/docker /usr/local/bin/docker

# Nextflow's preinstalled JAR is root-only upstream. A launcher using the
# calling UID needs to read it without changing ownership of docker.sock.
ENV NXF_OFFLINE=true
RUN chmod a+r "$NXF_HOME"/framework/*/*.jar && docker --version && nextflow -version

COPY main.nf nextflow.config modules.json ./
COPY conf/ conf/
COPY envs/ envs/
COPY assets/ assets/
COPY bin/ bin/
COPY lib/ lib/
COPY modules/ modules/
COPY subworkflows/ subworkflows/

RUN nextflow config -profile docker -flat . > /dev/null

ENTRYPOINT ["nextflow"]
CMD ["config", "-profile", "docker", "-flat", "."]

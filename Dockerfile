FROM debian:bookworm-slim@sha256:e67eeead736ff7bbe258ef088bff683635c561b1fcfefad0806c1df4ab49ce0e

ARG HAL_REVISION=50b676472ea5e7a33ce6e6284bc6356f5159d40e
ARG YOSYS_VERSION=0.23-6
ARG Z3_VERSION=4.8.12-3.1
ARG BUILD_JOBS=4

RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        build-essential ca-certificates cmake git libboost-system-dev \
        libigraph-dev libreadline-dev "libz3-dev=${Z3_VERSION}" lsb-release \
        ninja-build pkg-config pybind11-dev python3-dev "python3-z3=${Z3_VERSION}" \
        rapidjson-dev "yosys=${YOSYS_VERSION}" "z3=${Z3_VERSION}" \
    && rm -rf /var/lib/apt/lists/*

# O instalador espera share/hal/defaults mesmo quando a interface gráfica está desativada.
RUN git clone --depth 1 --branch v4.4.1 https://github.com/emsec/hal.git /tmp/hal-src \
    && test "$(git -C /tmp/hal-src rev-parse HEAD)" = "${HAL_REVISION}" \
    && cmake -S /tmp/hal-src -B /tmp/hal-build -G Ninja \
        -DCMAKE_BUILD_TYPE=MinSizeRel -DCMAKE_INSTALL_PREFIX=/opt/hal \
        -DCMAKE_INSTALL_LIBDIR=lib -DPL_GUI=OFF -DPL_GEXF_WRITER=OFF -DPL_GRAPH_ALGORITHM=OFF \
        -DPL_NETLIST_PREPROCESSING=OFF -DUSE_VENDORED_IGRAPH=OFF -DENABLE_INSTALL_LDCONFIG=OFF \
    && cmake --build /tmp/hal-build --parallel "${BUILD_JOBS}" \
    && mkdir -p /tmp/hal-build/share/hal/defaults \
    && cmake --install /tmp/hal-build \
    && mkdir -p /usr/local/share/lockdown-frente1 \
    && git -C /tmp/hal-src rev-parse HEAD > /usr/local/share/lockdown-frente1/hal-revision \
    && rm -rf /tmp/hal-src /tmp/hal-build

ENV HAL_BASE_PATH=/opt/hal \
    LD_LIBRARY_PATH=/opt/hal/lib \
    PATH=/opt/hal/bin:${PATH} \
    PYTHONPATH=/opt/hal/lib \
    HOME=/tmp

WORKDIR /app
COPY verificacao/ ./verificacao/
USER 65534:65534
CMD ["bash", "verificacao/executar.sh"]

FROM eclipse-temurin:8-jdk-noble AS java8
FROM eclipse-temurin:17-jdk-noble AS java17
FROM eclipse-temurin:21-jdk-noble AS java21
FROM eclipse-temurin:25-jdk-noble AS java25
FROM maven:3.9.11-eclipse-temurin-21 AS maven
FROM rust:1-slim-trixie AS rust
RUN cp -a "$(rustc --print sysroot)" /opt/rust
FROM node:24-trixie-slim
ARG DSH_VERSION=0.2.2-rc.5
ARG KOTLIN_VERSION=2.3.0
ARG LAB_UID=1000
ARG LAB_GID=1000
RUN apt-get update && apt-get install -y --no-install-recommends \
    bash ca-certificates curl git jq ripgrep unzip zip procps iproute2 socat \
    python3 python3-pip python3-venv build-essential pkg-config libssl-dev \
    ruby ruby-dev ruby-bundler libyaml-dev zlib1g-dev \
    libfreetype6 fontconfig libasound2t64 libx11-6 libxext6 libxi6 libxrender1 libxtst6 libatomic1 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=java8 /opt/java/openjdk /opt/jdks/8
COPY --from=java17 /opt/java/openjdk /opt/jdks/17
COPY --from=java21 /opt/java/openjdk /opt/jdks/21
COPY --from=java25 /opt/java/openjdk /opt/jdks/25
COPY --from=maven /usr/share/maven /opt/maven
COPY --from=rust /opt/rust /opt/rust
RUN curl -fsSL --retry 3 "https://github.com/JetBrains/kotlin/releases/download/v${KOTLIN_VERSION}/kotlin-compiler-${KOTLIN_VERSION}.zip" -o /tmp/kotlin.zip \
    && unzip -q /tmp/kotlin.zip -d /opt \
    && mv /opt/kotlinc /opt/kotlin && rm /tmp/kotlin.zip
ENV JAVA_HOME=/opt/jdks/25
ENV PATH=/opt/jdks/25/bin:/opt/kotlin/bin:/opt/maven/bin:/opt/rust/bin:$PATH
RUN for j in 8 17 21 25; do /opt/jdks/$j/bin/java -version && /opt/jdks/$j/bin/javac -version || exit 1; done \
    && mvn -version && kotlinc -version && rustc --version && cargo --version \
    && ruby --version && bundle --version && python3 --version
# Node image already owns uid/gid 1000; other non-root host IDs supported.
RUN set -eux; \
    test "$LAB_UID" -gt 0; test "$LAB_GID" -gt 0; \
    if ! getent group "$LAB_GID" >/dev/null; then groupadd -g "$LAB_GID" lab; fi; \
    if [ "$LAB_UID" = 1000 ]; then usermod -d /home/lab -g "$LAB_GID" node; \
    else useradd -M -u "$LAB_UID" -g "$LAB_GID" -d /home/lab -s /bin/bash lab; fi; \
    mkdir -p /workspace /home/lab /opt/lab; \
    chown "$LAB_UID:$LAB_GID" /workspace /home/lab
RUN npm install -g "@deepseek-ai/dsh@${DSH_VERSION}" pnpm@10.34.9 \
    && dsh --version && npm cache clean --force
COPY docker/agent/entrypoint.sh /usr/local/bin/lab-entrypoint
COPY docker/agent/with-java /usr/local/bin/with-java
COPY config/harness.patch.yml /opt/lab/harness.patch.yml
# Normalize even if unpacked/edited on Windows.
RUN sed -i 's/\r$//' /usr/local/bin/lab-entrypoint /usr/local/bin/with-java \
    && chmod 755 /usr/local/bin/lab-entrypoint /usr/local/bin/with-java
ENV HOME=/home/lab DSH_HOME=/home/lab/.dsh
ENV CARGO_HOME=/home/lab/.cargo GEM_HOME=/home/lab/.gems
USER ${LAB_UID}:${LAB_GID}
WORKDIR /workspace
ENTRYPOINT ["/usr/local/bin/lab-entrypoint"]
CMD ["web"]

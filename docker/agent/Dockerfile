FROM eclipse-temurin:25-jdk-noble AS java
FROM node:24-trixie-slim
ARG DSH_VERSION=0.2.2-rc.5
ARG LAB_UID=1000
ARG LAB_GID=1000
RUN apt-get update && apt-get install -y --no-install-recommends \
    bash ca-certificates curl git jq ripgrep unzip zip procps iproute2 socat \
    python3 python3-pip python3-venv build-essential pkg-config \
    maven libfreetype6 fontconfig \
    && rm -rf /var/lib/apt/lists/*
COPY --from=java /opt/java/openjdk /opt/java/openjdk
ENV JAVA_HOME=/opt/java/openjdk
ENV PATH=/opt/java/openjdk/bin:$PATH
RUN java -version && mvn -version
# Node image already owns uid/gid 1000; arbitrary non-root host uid/gid supported.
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
COPY config/harness.patch.yml /opt/lab/harness.patch.yml
RUN chmod 755 /usr/local/bin/lab-entrypoint
ENV HOME=/home/lab DSH_HOME=/home/lab/.dsh
USER ${LAB_UID}:${LAB_GID}
WORKDIR /workspace
ENTRYPOINT ["/usr/local/bin/lab-entrypoint"]
CMD ["web"]

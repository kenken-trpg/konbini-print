FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends \
    libreoffice-writer libreoffice-calc libreoffice-impress fonts-noto-cjk fonts-liberation \
    && rm -rf /var/lib/apt/lists/*
ENV HOME=/tmp
WORKDIR /tmp
USER 65534:65534
COPY convert.sh /convert.sh
ENTRYPOINT ["/bin/sh","/convert.sh"]

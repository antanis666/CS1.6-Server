FROM debian:bookworm-slim
RUN dpkg --add-architecture i386 && apt-get update && apt-get install -y --no-install-recommends \
    python3 libc6:i386 libstdc++6:i386 libgcc-s1:i386 zlib1g:i386 ca-certificates \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY AGENTS.md cs install.sh install-aqs.sh panel.py management.py settings.py performance.py leaderboard.py live.* index.html ui.js admin.js style.css ./
COPY config/ config/
COPY downloads/maps/ downloads/maps/
RUN sha256sum -c config/maps.sha256
ENV HOME=/tmp
USER 1000:1000
CMD ["./cs","web"]

FROM debian:trixie-slim
RUN apt-get update && apt-get install -y --no-install-recommends python3-qgis qgis-providers fonts-dejavu-core fonts-noto-core && rm -rf /var/lib/apt/lists/*
ENV QT_QPA_PLATFORM=offscreen

FROM debian:bookworm-slim
ENV DEBIAN_FRONTEND=noninteractive PYTHONUNBUFFERED=1 DISPLAY=:99 HEADLESS=0 WINDOW_W=412 WINDOW_H=915
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 python3-pip firefox-esr xvfb x11vnc novnc websockify fluxbox wmctrl xdotool x11-utils \
    ca-certificates curl wget unzip fonts-noto fonts-noto-color-emoji procps \
 && rm -rf /var/lib/apt/lists/*
# geckodriver (arch-aware)
RUN ARCH=$(dpkg --print-architecture) && \
    case "$ARCH" in amd64) GD=linux64;; arm64) GD=linux-aarch64;; *) GD=linux64;; esac && \
    wget -q "https://github.com/mozilla/geckodriver/releases/download/v0.35.0/geckodriver-v0.35.0-$GD.tar.gz" -O /tmp/gd.tgz && \
    tar -xzf /tmp/gd.tgz -C /usr/local/bin && rm /tmp/gd.tgz && chmod +x /usr/local/bin/geckodriver
RUN useradd -m -s /bin/bash botuser
WORKDIR /app
COPY requirements.txt .
RUN pip3 install --no-cache-dir --break-system-packages -r requirements.txt
COPY . .
RUN chmod +x start-server.sh && mkdir -p /app/data && chown -R botuser:botuser /app
USER botuser
EXPOSE 6080
CMD ["./start-server.sh"]

ARG BUILD_FROM=ghcr.io/home-assistant/base:3.24
FROM ${BUILD_FROM}

RUN apk add --no-cache python3 py3-paho-mqtt py3-cryptography tzdata

COPY app /app

ENTRYPOINT ["python3", "-u", "/app/main.py"]

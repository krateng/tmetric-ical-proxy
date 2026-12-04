FROM ghcr.io/astral-sh/uv:python3.13-alpine
WORKDIR /app
COPY server.py server.py.lock .
RUN uv export --script server.py --locked --no-hashes -o requirements.txt \
    && uv pip install --system -r requirements.txt
EXPOSE 4242
CMD ["python", "server.py"]
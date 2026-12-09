#!/usr/bin/env python3
"""
boise-proxy: minimal authenticated HTTP forward proxy (Python stdlib only).

Supports:
  - absolute-URI forward requests (plain HTTP)
  - CONNECT tunnels (HTTPS and any other TCP destination)

Authentication: HTTP Basic "Proxy-Authorization" (PROXY_USER / PROXY_PASS env).

Run:
  PROXY_USER=alice PROXY_PASS=secret PROXY_PORT=8080 python3 proxy.py

This is a plain personal-use proxy. It forwards your own traffic through the
machine it runs on. Use it for privacy and lawful access, and respect the
terms of the sites you visit.
"""

import asyncio
import base64
import hmac
import os
from urllib.parse import urlsplit

LISTEN_HOST = os.environ.get("PROXY_HOST", "0.0.0.0")
LISTEN_PORT = int(os.environ.get("PROXY_PORT", "8080"))
PROXY_USER = os.environ.get("PROXY_USER", "")
PROXY_PASS = os.environ.get("PROXY_PASS", "")

BUFFER = 64 * 1024
READ_HEADER_TIMEOUT = 30
CONNECT_TIMEOUT = 20


def log(msg: str) -> None:
    print(msg, flush=True)


def check_auth(header_value: str) -> bool:
    if not PROXY_USER:
        return False
    if not header_value.lower().startswith("basic "):
        return False
    try:
        raw = base64.b64decode(header_value.split(None, 1)[1]).decode("utf-8", "replace")
    except Exception:
        return False
    user, sep, pw = raw.partition(":")
    return (
        bool(sep)
        and hmac.compare_digest(user, PROXY_USER)
        and hmac.compare_digest(pw, PROXY_PASS)
    )


async def pipe(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    try:
        while True:
            data = await reader.read(BUFFER)
            if not data:
                break
            writer.write(data)
            await writer.drain()
    except (ConnectionError, asyncio.TimeoutError):
        pass
    finally:
        try:
            writer.close()
        except Exception:
            pass


async def reply(
    writer: asyncio.StreamWriter, status: bytes, extra: bytes = b""
) -> None:
    try:
        writer.write(
            b"HTTP/1.1 "
            + status
            + b"\r\n"
            + extra
            + b"Content-Length: 0\r\nConnection: close\r\n\r\n"
        )
        await writer.drain()
    except ConnectionError:
        pass
    writer.close()


def parse_head(head: bytes):
    lines = head.decode("latin-1").split("\r\n")
    request_line = lines[0]
    parts = request_line.split()
    if len(parts) != 3:
        return None
    method, target, version = parts
    headers = {}
    order = []
    for line in lines[1:]:
        if not line:
            continue
        key, sep, value = line.partition(":")
        if not sep:
            continue
        k = key.strip().lower()
        headers[k] = value.strip()
        order.append(k)
    return method, target, version, headers, order


async def handle(client_reader: asyncio.StreamReader, client_writer: asyncio.StreamWriter) -> None:
    peer = client_writer.get_extra_info("peername")
    try:
        head = await asyncio.wait_for(
            client_reader.readuntil(b"\r\n\r\n"), timeout=READ_HEADER_TIMEOUT
        )
    except Exception:
        client_writer.close()
        return

    parsed = parse_head(head)
    if parsed is None:
        await reply(client_writer, b"400 Bad Request")
        return
    method, target, version, headers, order = parsed

    if not check_auth(headers.get("proxy-authorization", "")):
        await reply(
            client_writer,
            b"407 Proxy Authentication Required",
            b'Proxy-Authenticate: Basic realm="boise-proxy"\r\n',
        )
        log(f"auth-fail {peer}")
        return

    if method == "CONNECT":
        host, _, port_s = target.partition(":")
        port = int(port_s) if port_s else 443
        try:
            remote_reader, remote_writer = await asyncio.wait_for(
                asyncio.open_connection(host, port), timeout=CONNECT_TIMEOUT
            )
        except Exception:
            await reply(client_writer, b"502 Bad Gateway")
            return
        try:
            client_writer.write(b"HTTP/1.1 200 Connection Established\r\n\r\n")
            await client_writer.drain()
        except ConnectionError:
            remote_writer.close()
            client_writer.close()
            return
        log(f"CONNECT {host}:{port} {peer}")
        await asyncio.gather(
            pipe(client_reader, remote_writer),
            pipe(remote_reader, client_writer),
        )
        return

    # Plain HTTP forward: request target must be an absolute URI.
    u = urlsplit(target)
    if u.scheme not in ("http", "https") or not u.hostname:
        await reply(client_writer, b"400 Bad Request")
        return
    port = u.port or (443 if u.scheme == "https" else 80)
    path = u.path or "/"
    if u.query:
        path += "?" + u.query

    out_lines = [f"{method} {path} {version}"]
    hop_by_hop = {
        "proxy-authorization",
        "proxy-connection",
        "connection",
        "keep-alive",
        "te",
        "trailers",
        "transfer-encoding",
        "upgrade",
    }
    for k in order:
        if k in hop_by_hop:
            continue
        out_lines.append(f"{k}: {headers[k]}")
    if "host" not in headers:
        out_lines.append(f"Host: {u.hostname}:{port}")
    out_lines.append("Connection: close")
    payload = ("\r\n".join(out_lines) + "\r\n\r\n").encode("latin-1")

    try:
        remote_reader, remote_writer = await asyncio.wait_for(
            asyncio.open_connection(u.hostname, port), timeout=CONNECT_TIMEOUT
        )
    except Exception:
        await reply(client_writer, b"502 Bad Gateway")
        return
    remote_writer.write(payload)
    await remote_writer.drain()
    log(f"{method} {u.hostname}:{port} {peer}")
    await asyncio.gather(
        pipe(client_reader, remote_writer),
        pipe(remote_reader, client_writer),
    )


async def main() -> None:
    if not PROXY_USER or not PROXY_PASS:
        log("FATAL: set PROXY_USER and PROXY_PASS environment variables")
        raise SystemExit(1)
    server = await asyncio.start_server(handle, LISTEN_HOST, LISTEN_PORT)
    log(f"boise-proxy listening on {LISTEN_HOST}:{LISTEN_PORT}")
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass

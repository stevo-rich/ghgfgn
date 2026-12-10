#!/usr/bin/env python3
"""
boise-socks5: minimal authenticated SOCKS5 proxy (Python stdlib only).

Implements RFC 1928 (CONNECT only) and RFC 1929 (username/password auth).
UDP ASSOCIATE and BIND are intentionally not supported.

Run:
  PROXY_USER=alice PROXY_PASS=secret SOCKS_PORT=1080 python3 socks5.py
"""

import asyncio
import hmac
import os
import socket
import struct

LISTEN_HOST = os.environ.get("PROXY_HOST", "0.0.0.0")
LISTEN_PORT = int(os.environ.get("SOCKS_PORT", "1080"))
PROXY_USER = os.environ.get("PROXY_USER", "")
PROXY_PASS = os.environ.get("PROXY_PASS", "")

BUFFER = 64 * 1024
CONNECT_TIMEOUT = 20


def log(msg: str) -> None:
    print(msg, flush=True)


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


async def reply_fail(writer: asyncio.StreamWriter, rep: int) -> None:
    try:
        writer.write(b"\x05" + bytes([rep]) + b"\x00\x01\x00\x00\x00\x00\x00\x00")
        await writer.drain()
    except ConnectionError:
        pass
    writer.close()


async def handle(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    peer = writer.get_extra_info("peername")
    try:
        # --- method negotiation ---
        ver, nmethods = await reader.readexactly(2)
        if ver != 5 or nmethods == 0:
            writer.close()
            return
        methods = await reader.readexactly(nmethods)
        if 0x02 not in methods:  # require username/password
            writer.write(b"\x05\xff")
            await writer.drain()
            writer.close()
            return
        writer.write(b"\x05\x02")
        await writer.drain()

        # --- username/password auth (RFC 1929) ---
        aver, ulen = await reader.readexactly(2)
        if aver != 1:
            writer.close()
            return
        user = (await reader.readexactly(ulen)).decode("utf-8", "replace")
        plen = (await reader.readexactly(1))[0]
        pw = (await reader.readexactly(plen)).decode("utf-8", "replace")
        ok = (
            bool(PROXY_USER)
            and hmac.compare_digest(user, PROXY_USER)
            and hmac.compare_digest(pw, PROXY_PASS)
        )
        writer.write(b"\x01\x00" if ok else b"\x01\x01")
        await writer.drain()
        if not ok:
            log(f"auth-fail {peer}")
            writer.close()
            return

        # --- request ---
        ver, cmd, _rsv, atyp = await reader.readexactly(4)
        if ver != 5 or cmd != 1:  # CONNECT only
            await reply_fail(writer, 0x07)
            return
        if atyp == 1:
            host = socket.inet_ntoa(await reader.readexactly(4))
        elif atyp == 3:
            ln = (await reader.readexactly(1))[0]
            host = (await reader.readexactly(ln)).decode("utf-8", "replace")
        elif atyp == 4:
            host = socket.inet_ntop(socket.AF_INET6, await reader.readexactly(16))
        else:
            await reply_fail(writer, 0x08)
            return
        port = struct.unpack(">H", await reader.readexactly(2))[0]

        try:
            remote_reader, remote_writer = await asyncio.wait_for(
                asyncio.open_connection(host, port), timeout=CONNECT_TIMEOUT
            )
        except Exception:
            await reply_fail(writer, 0x05)
            return

        writer.write(b"\x05\x00\x00\x01\x00\x00\x00\x00\x00\x00")
        await writer.drain()
        log(f"CONNECT {host}:{port} {peer}")
        await asyncio.gather(pipe(reader, remote_writer), pipe(remote_reader, writer))

    except (asyncio.IncompleteReadError, ConnectionError):
        try:
            writer.close()
        except Exception:
            pass


async def main() -> None:
    if not PROXY_USER or not PROXY_PASS:
        log("FATAL: set PROXY_USER and PROXY_PASS environment variables")
        raise SystemExit(1)
    server = await asyncio.start_server(handle, LISTEN_HOST, LISTEN_PORT)
    log(f"boise-socks5 listening on {LISTEN_HOST}:{LISTEN_PORT}")
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass

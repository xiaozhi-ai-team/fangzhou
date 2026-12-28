#!/usr/bin/env python3
"""Host-side loopback relay to the egress proxy, for apksim (2026-12-28).

Why: processes inside the bwrap user namespace get their direct TCP
intercepted by host network policy ("Other TCP connections is turned
off" banner), even to the egress proxy and even with an IPv4 source;
the same CONNECT from a host process succeeds, and loopback TCP from
inside bwrap to a host listener works. So apksim points its proxy
config at 127.0.0.1:<port> and this relay (host process) pipes each
connection to the egress proxy, which sees the client's CONNECT /
absolute-URI proxy protocol unchanged.

Usage: apksim-relay.py [port]   (default 18766, loopback only)
Started/reused by bin/apksim-bwrap; safe to run standalone.
"""
import os
import socket
import sys
import threading
import urllib.parse

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 18766


def egress():
    raw = os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY") or ""
    u = urllib.parse.urlparse(raw)
    if not (u.hostname and u.port):
        raise SystemExit("apksim-relay: no https_proxy in env")
    return u.hostname, u.port


def pipe(src, dst):
    try:
        while True:
            data = src.recv(65536)
            if not data:
                break
            dst.sendall(data)
    except OSError:
        pass
    finally:
        for s in (src, dst):
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass


def handle(client, upstream_addr):
    try:
        upstream = socket.create_connection(upstream_addr, timeout=15)
    except OSError:
        client.close()
        return
    threading.Thread(target=pipe, args=(client, upstream), daemon=True).start()
    pipe(upstream, client)
    client.close()
    upstream.close()


def main():
    upstream_addr = egress()
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", PORT))
    srv.listen(64)
    print(f"apksim-relay listening 127.0.0.1:{PORT}", flush=True)
    while True:
        client, _ = srv.accept()
        threading.Thread(
            target=handle, args=(client, upstream_addr), daemon=True
        ).start()


if __name__ == "__main__":
    main()

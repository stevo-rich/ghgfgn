# Connection details — Boise, Idaho (US) exit

Fill these five fields in any proxy app (HTTP proxy profile). Where the values
come from depends on which route you pick — see `README.md` for the full guide.

```
Protocol : HTTP        (apps may call this "HTTP/HTTPS proxy"; CONNECT is
                        tunneled automatically for https:// sites)
Host     : ____________
Port     : ____________
Username : ____________
Password : ____________
```

Some apps ask for a second "SOCKS5" profile instead — same host/port/user/pass
format, protocol `SOCKS5`. Use whatever your app and provider support.

---

## Route A — self-hosted VPS (details are generated for you)

Run `server/setup.sh` on the VPS. It installs **both** an HTTP proxy and a
SOCKS5 proxy (same credentials) and prints this block, fully filled in:

```
Profile 1 — HTTP proxy:
  Protocol : HTTP
  Host     : <public IP of your Boise VPS>
  Port     : 8080
  Username : u_xxxxxxxxxxxx
  Password : p_xxxxxxxxxxxxxxxxxxxx

Profile 2 — SOCKS5 proxy (same credentials):
  Protocol : SOCKS5
  Host     : <public IP of your Boise VPS>
  Port     : 1080
  Username : u_xxxxxxxxxxxx
  Password : p_xxxxxxxxxxxxxxxxxxxx
```

Credentials live in `/etc/boise-proxy.env` on the server (rotate them any time
by editing that file and running `systemctl restart boise-proxy`).

## Route B — residential proxy provider (details come from their dashboard)

Providers gate you through one shared gateway host; your account's username
encodes the location. **The exact username syntax changes per provider — the
dashboard always shows the authoritative values.** Common shapes:

| Provider | Gateway (example) | Port (example) | Username pattern (example) |
|---|---|---|---|
| Bright Data | `brd.superproxy.io` | 22225 / 33333 | `brd-customer-<id>-zone-<zone>-country-us-city-boise` (+ session suffix for a sticky IP) |
| Oxylabs | `pr.oxylabs.io` | 7777 | `customer-<id>-country-us-city-boise` |
| Decodo (Smartproxy) | `gate.decodo.com` | 10001+ | `user-<name>-country-us-city-boise` |
| IPRoyal | `geo.iproyal.com` | 12321 | `username-boise-id-us` style region pin |
| DataImpulse | `gw.dataimpulse.com` | 823 | region pin in username (city targeting billed at 2×) |
| ProxyWing (Boise home lines) | from dashboard | from dashboard | select city `Boise`, provider Sparklight/CenturyLink |

Notes that matter for Boise specifically:

- Boise is a **small market**. City pools are thin; some providers silently
  fall back to "somewhere in Idaho" or "somewhere in the US". Always verify
  with the checker (`README.md`, Testing) after connecting.
- Use a **sticky session** if you need the same IP to persist (the username
  carries a session ID you choose and keep).
- Protocols: HTTP(S) is universal; SOCKS5 support varies (Bright Data routes
  SOCKS5 through their Proxy Manager).

## Route C — consumer VPN app (no proxy fields needed)

NordVPN (Boise — virtual location), ExpressVPN ("USA – Boise" — virtual),
PIA (Idaho servers). Connect in their app instead of entering proxy details.
PIA also offers a SOCKS5 proxy endpoint on subscription if your app needs
host/port/user/pass fields.

---

**Reminder:** none of these make traffic "unflaggable". A VPN or VPS exit is a
VPN/datacenter IP that sophisticated fraud systems recognize as such; a
residential exit looks like a home line but behavior still matters. This kit is
for privacy, access and geo-testing — not for defeating site security systems.

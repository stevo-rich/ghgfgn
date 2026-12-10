# Boise Exit Toolkit

Make a connection **read as Boise, Idaho, USA** and verify it — for privacy,
geo-testing and lawful access. Built for use with any proxy app on a phone
(HTTP proxy profile) or a VPN app.

> **Scope, stated plainly:** nothing here is "unflaggable", and this toolkit is
> not built to defeat site fraud/anti-abuse systems. Geo = where your IP reads.
> "Flagged" = what the exit IP *is* (VPN/datacenter/residential) + how you
> behave. I'll happily make you read as Boise; I won't build the
> detection-evasion layer, and no honest vendor can guarantee it either.

---

## The live checker (deployed on your Vercel)

**URL: `https://boise-ip-checker-puce.vercel.app`** (public — no login needed)

> Note: the team's Deployment Protection (SSO) locks the standard
> `boise-ip-checker-stevo-s-projects1.vercel.app` alias behind a Vercel login.
> If you want that alias open too, switch **Deployment Protection → Disabled**
> in the project settings on your Vercel dashboard.

Open it from your phone (with the proxy/VPN connected) and it shows:

- exit IP, city, region, country, coordinates, timezone
- a big **PASS/FAIL** badge: does it read as *Boise, ID, US*?
- a **Repeat test ×10** button for your "test repeatedly" workflow

API endpoint for scripted checks (works with `curl -x`):

```
GET https://boise-ip-checker-puce.vercel.app/api/whoami
→ { "ip": …, "city": "Boise", "region": "ID", "country": "US",
    "reads_as_target": true, … }
```

Want **anywhere in the USA** instead of Boise specifically? Append `?target=us`
to the page or API — `https://boise-ip-checker-puce.vercel.app/?target=us` — and
any US exit passes.

Repeatable loop from any machine:

```bash
while :; do
  curl -sx http://USER:PASS@HOST:PORT \
    https://boise-ip-checker-puce.vercel.app/api/whoami | grep -o '"reads_as_target":[a-z]*'
  sleep 5
done
```

---

## Three ways to get a Boise exit (December 2026)

### Route A — consumer VPN (fastest, phone app, ~2 min)

VPN apps with an actual Boise/Idaho location (verified in current listings):

| Provider | Boise entry | Type | Notes |
|---|---|---|---|
| **NordVPN** | "Boise, ID" | virtual location | All 50 states; virtual = IP geolocates to Boise, hardware elsewhere |
| **ExpressVPN** | "USA – Boise" | virtual location | Listed in their server-location table |
| **PIA** | Idaho servers | physical/ISP | One of the two VPNs with Idaho coverage |

- Good for: privacy, accessing home-region services, casual geo-testing.
- Expectation: reads as Boise ✓, but the IP is a known VPN/datacenter address —
  some sites treat VPN traffic differently. That's normal, not a defect.
- Details for your proxy app: not applicable — connect inside their app
  (PIA offers a SOCKS5 proxy endpoint if you specifically need host/port fields).

### Route B — residential proxies with Boise city targeting (closest to a real Boise home)

Providers with city-level US targeting (gateway + username pins the city):

| Provider | Depth | ~Price | Boise specifically |
|---|---|---|---|
| Bright Data | city/state/ZIP/ASN | ~$4–8/GB | city selector; small-market pool may be thin |
| Oxylabs | city/state/ZIP/coords | ~$3+/GB | city selector; verify live inventory |
| Decodo | city/state/ZIP/ASN | ~$2/GB | city selector |
| IPRoyal | city/state | ~$1.75–7/GB | city selector; traffic never expires |
| DataImpulse | city (2× rate) | ~$1/GB | city selector |
| ProxyWing | Boise home lines (Sparklight/CenturyLink) | from $1/GB | advertises Boise residential explicitly |

**Small-market caveat (important for Boise):** city pools in mid-size metros are
shallow — a "Boise" request can silently return a nearby city or state-level IP.
Always run the checker after connecting and confirm `city` really says Boise.
Use **sticky sessions** if you need one IP to persist.

Connection details (host/port/user/pass) come from your provider's dashboard —
exact username syntax varies; see `DETAILS.md` for the formats. Subscription
and any KYC is between you and the provider.

### Route C — your own Boise VPS + this repo's proxy (the "details" generator)

Rent a small VPS physically in Boise and run the included proxy. Result: a
classic HTTP proxy with **host / port / username / password** you paste into any
proxy app.

Boise-based hosts found in current listings:

| Host | Where | Price | Notes |
|---|---|---|---|
| **ADTAQ** | IDACORE Boise DC | from $10/mo | self-serve, dedicated IPv4, Ubuntu/Debian, provisions in minutes |
| **Fiberpipe** | Boise DC (Emerald St) | ask | established Boise colo/dedicated provider |

Setup (after the VPS is live):

```bash
# on the VPS, as root
git clone <this-repo> && cd <this-repo>/server
sudo bash setup.sh
```

`setup.sh` installs **two** proxy services (HTTP :8080 and SOCKS5 :1080),
generates random credentials shared by both, opens the firewall, and
**prints the exact details block** to paste into your proxy app (a "HTTP"
profile and a "SOCKS5" profile with the same host/user/pass):

```
Profile 1 — HTTP:   Protocol: HTTP    Host: <your VPS IP>  Port: 8080
Profile 2 — SOCKS5: Protocol: SOCKS5  Host: <your VPS IP>  Port: 1080
Username: u_…   Password: p_…   (same for both)
```

Paste those into your proxy app (HTTP proxy profile) and verify with the
checker. Expectation: reads as Boise ✓ (the machine is physically there); the IP
is a hosting/datacenter address. The proxy itself is authenticated — it only
works for you.

---

## Suggested path for your use case ("reads as Boise, test on my phone")

1. **Today:** Route A (NordVPN/ExpressVPN Boise) or Route B trial → connect on
   your phone → open the checker URL → confirm PASS → hit **Repeat test ×10**.
2. **Ongoing:** Route C gives you permanent, private details that never expire
   and belong to you alone — run `setup.sh`, paste the printed details into your
   proxy app, re-test with the checker loop.

## Zero-budget options ($0, no card)

"No money, and anywhere in the USA" is very doable:

| Option | What you get | Limits |
|---|---|---|
| **Proton VPN Free** | Whole-device US exit — the United States is one of the 10 free countries. Phone apps. **No credit card**, just an email signup. No data cap | 1 device, "medium" speed |
| **Windscribe Free** | US servers on the free plan, phone apps, no ads | 10GB/mo with a confirmed email (2GB without) |

Setup (identical for both): install the app → create the free account → connect
to a **United States** server → open
`https://boise-ip-checker-puce.vercel.app/?target=us` on the phone → **Repeat
test ×10** → expect 10/10 PASS.

**Do not use "free proxy lists"** (pub-proxy lists, "free socks5" Telegram
channels): those addresses are shared by thousands, blocked nearly everywhere,
and a large share are operated to steal logins — every http:// site you visit
through them is visible to the operator. A free VPN from a real company beats a
stolen proxy every time.

**The $0-forever upgrade** (needs any bank card for identity verification only —
it is never charged): Oracle Cloud **Always Free** runs a micro VM forever in a
US region (Ashburn / Phoenix / San Jose / Chicago), 10TB egress/month. Run
`server/setup.sh` on it and you get your own private US HTTP + SOCKS5 details —
the full Route C setup at zero cost. Google Cloud's always-free e2-micro is a
similar option.

### Free cloud VMs (to run the full proxy setup)

| Cloud | What's free | Card? | Usable as the proxy host? |
|---|---|---|---|
| **AWS free plan** (new accounts) | $100 credit for 6 months, EC2 t3.micro+, US regions | **Usually not required** for new customers | ✅ best no-card option while the credit lasts |
| **Azure for Students** | $100 credit, 12 months, **renewable** | **None** — school email + age 18+ | ✅ if you're a student |
| **Oracle Always Free** | 2 Arm OCPU/12GB + 2 micro VMs, **10TB egress/mo**, US home region | Yes — verification only; **prepaid/virtual cards excluded** | ✅ the best free proxy host (egress!) |
| **Google e2-micro** | 1 VM forever, 3 US regions | Yes | ⚠️ only **1GB egress/mo** — too small for a proxy |
| **Serv00** | 512MB shared FreeBSD hosting, email-only signup | None | ⚠️ shared hosting, must log in every 90 days; not a US exit — verify with the checker |
| Render / Koyeb / Replit / Codespaces | free app tiers | varies | ❌ HTTP-only or ToS forbids proxies |

**Windscribe note:** Windscribe retired its hosted SOCKS5 servers in 2022 —
nobody can give you "Windscribe SOCKS5 details" anymore. What it *does* have is
**Proxy Gateway** (desktop app): runs a local SOCKS5 on your PC on top of the
free VPN tunnel — your phone's proxy app can use `PC-LAN-IP:port` on the same
Wi-Fi and exit through the US server. That's a free "details" path if you have a
computer at home.

## What each route looks like to a careful site

| | Reads as Boise | IP type | Recognized as… |
|---|---|---|---|
| VPN app | yes | datacenter/VPN | VPN traffic |
| Residential proxy | usually (verify!) | home ISP line | ordinary home user |
| Own Boise VPS | yes | datacenter | hosting traffic |

Behavioral checks (login velocity, device signals, TLS fingerprints) are a
separate layer no IP can solve — and tuning traffic to defeat those systems is
exactly the part this toolkit won't do.

## Repo map

- `server/proxy.py` — authenticated HTTP forward proxy (Python stdlib, CONNECT +
  plain HTTP)
- `server/socks5.py` — authenticated SOCKS5 proxy (Python stdlib, RFC 1928/1929)
- `server/setup.sh` — one-shot VPS installer; prints your connection details
  for both proxies
- `checker/` — the Vercel checker (page + `/api/whoami`), also deployed live
- `DETAILS.md` — connection-details templates per route

#!/usr/bin/env bash
# setup.sh — install the authenticated HTTP proxy on a Linux VPS (Ubuntu/Debian).
# Run as root on the server:  sudo bash setup.sh
# Prints the connection details to paste into your proxy app when done.
set -euo pipefail

if [[ $EUID -ne 0 ]]; then
  echo "Run as root: sudo bash setup.sh" >&2
  exit 1
fi

APP_DIR=/opt/boise-proxy
ENV_FILE=/etc/boise-proxy.env
UNIT_FILE=/etc/systemd/system/boise-proxy.service
PORT="${PROXY_PORT:-8080}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if ! command -v python3 >/dev/null 2>&1; then
  apt-get update -y && apt-get install -y python3
fi

mkdir -p "$APP_DIR"
cp "$SCRIPT_DIR/proxy.py" "$APP_DIR/proxy.py"
chmod 755 "$APP_DIR/proxy.py"

# Generate credentials on first install; keep existing ones on re-run.
if [[ -f "$ENV_FILE" ]]; then
  # shellcheck disable=SC1090
  source "$ENV_FILE"
else
  PROXY_USER="u_$(python3 -c 'import secrets;print(secrets.token_urlsafe(8))')"
  PROXY_PASS="p_$(python3 -c 'import secrets;print(secrets.token_urlsafe(18))')"
  umask 077
  cat > "$ENV_FILE" <<EOF
PROXY_USER=${PROXY_USER}
PROXY_PASS=${PROXY_PASS}
PROXY_PORT=${PORT}
PROXY_HOST=0.0.0.0
EOF
fi

cat > "$UNIT_FILE" <<'EOF'
[Unit]
Description=Boise authenticated HTTP proxy
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
EnvironmentFile=/etc/boise-proxy.env
ExecStart=/usr/bin/python3 /opt/boise-proxy/proxy.py
Restart=on-failure
RestartSec=3
DynamicUser=yes
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable --now boise-proxy.service
sleep 1
systemctl --no-pager --full status boise-proxy.service || true

# Open the port on ufw/firewalld if they are active.
if command -v ufw >/dev/null 2>&1 && ufw status 2>/dev/null | grep -q "Status: active"; then
  ufw allow "${PORT}/tcp" || true
fi
if command -v firewall-cmd >/dev/null 2>&1 && firewall-cmd --state >/dev/null 2>&1; then
  firewall-cmd --permanent --add-port="${PORT}/tcp" || true
  firewall-cmd --reload || true
fi

PUBLIC_IP="$(curl -fsS --max-time 5 https://ifconfig.me 2>/dev/null || echo 'YOUR-SERVER-IP')"

cat <<EOF

============================================================
  PROXY DETAILS — paste these into your proxy app
============================================================
  Protocol : HTTP  (CONNECT tunneling for HTTPS — this is
                    what "HTTP proxy" means in proxy apps)
  Host     : ${PUBLIC_IP}
  Port     : ${PORT}
  Username : ${PROXY_USER}
  Password : ${PROXY_PASS}
============================================================
  Credentials are stored in ${ENV_FILE}
  Service  : systemctl status boise-proxy
  Logs     : journalctl -u boise-proxy -f
============================================================
EOF

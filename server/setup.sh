#!/usr/bin/env bash
# setup.sh — install the authenticated HTTP + SOCKS5 proxies on a Linux VPS
# (Ubuntu/Debian). Run as root on the server:  sudo bash setup.sh
# Prints the connection details to paste into your proxy app when done.
set -euo pipefail

if [[ $EUID -ne 0 ]]; then
  echo "Run as root: sudo bash setup.sh" >&2
  exit 1
fi

APP_DIR=/opt/boise-proxy
ENV_FILE=/etc/boise-proxy.env
HTTP_PORT="${PROXY_PORT:-8080}"
SOCKS_PORT="${SOCKS_PORT:-1080}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if ! command -v python3 >/dev/null 2>&1; then
  apt-get update -y && apt-get install -y python3
fi

mkdir -p "$APP_DIR"
cp "$SCRIPT_DIR/proxy.py" "$APP_DIR/proxy.py"
cp "$SCRIPT_DIR/socks5.py" "$APP_DIR/socks5.py"
chmod 755 "$APP_DIR/proxy.py" "$APP_DIR/socks5.py"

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
PROXY_PORT=${HTTP_PORT}
SOCKS_PORT=${SOCKS_PORT}
PROXY_HOST=0.0.0.0
EOF
fi

write_unit() {
  local unit_name="$1" exec_script="$2"
  cat > "/etc/systemd/system/${unit_name}.service" <<EOF
[Unit]
Description=Boise ${unit_name}
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
EnvironmentFile=/etc/boise-proxy.env
ExecStart=/usr/bin/python3 ${APP_DIR}/${exec_script}
Restart=on-failure
RestartSec=3
DynamicUser=yes
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes

[Install]
WantedBy=multi-user.target
EOF
}

write_unit boise-proxy proxy.py
write_unit boise-socks5 socks5.py

systemctl daemon-reload
systemctl enable --now boise-proxy.service boise-socks5.service
sleep 1
systemctl --no-pager --full status boise-proxy.service || true
systemctl --no-pager --full status boise-socks5.service || true

# Open the ports on ufw/firewalld if they are active.
for port in "$HTTP_PORT" "$SOCKS_PORT"; do
  if command -v ufw >/dev/null 2>&1 && ufw status 2>/dev/null | grep -q "Status: active"; then
    ufw allow "${port}/tcp" || true
  fi
  if command -v firewall-cmd >/dev/null 2>&1 && firewall-cmd --state >/dev/null 2>&1; then
    firewall-cmd --permanent --add-port="${port}/tcp" || true
    firewall-cmd --reload || true
  fi
done

PUBLIC_IP="$(curl -fsS --max-time 5 https://ifconfig.me 2>/dev/null || echo 'YOUR-SERVER-IP')"

cat <<EOF

============================================================
  PROXY DETAILS — paste these into your proxy app
============================================================
  Profile 1 — HTTP proxy:
    Protocol : HTTP
    Host     : ${PUBLIC_IP}
    Port     : ${HTTP_PORT}
    Username : ${PROXY_USER}
    Password : ${PROXY_PASS}

  Profile 2 — SOCKS5 proxy (same credentials):
    Protocol : SOCKS5
    Host     : ${PUBLIC_IP}
    Port     : ${SOCKS_PORT}
    Username : ${PROXY_USER}
    Password : ${PROXY_PASS}
============================================================
  Credentials are stored in ${ENV_FILE}
  Services : systemctl status boise-proxy boise-socks5
  Logs     : journalctl -u boise-proxy -u boise-socks5 -f
============================================================
EOF

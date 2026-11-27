#!/usr/bin/env bash
# YB远程 服务端一键部署（Ubuntu/Debian/CentOS 等 Linux 云主机，需 root）
# 用法： sudo bash install.sh
set -euo pipefail

DIR=/opt/yb-remote-server
mkdir -p "$DIR"
cd "$DIR"

if ! command -v docker >/dev/null 2>&1; then
  echo "==> 安装 Docker"
  curl -fsSL https://get.docker.com | sh
  systemctl enable --now docker
fi

echo "==> 写入 docker-compose.yml"
cat > docker-compose.yml <<'YML'
services:
  hbbs:
    container_name: yb-hbbs
    image: rustdesk/rustdesk-server:latest
    command: hbbs -k _
    volumes:
      - ./data:/root
    network_mode: host
    depends_on:
      - hbbr
    restart: unless-stopped
  hbbr:
    container_name: yb-hbbr
    image: rustdesk/rustdesk-server:latest
    command: hbbr -k _
    volumes:
      - ./data:/root
    network_mode: host
    restart: unless-stopped
YML

echo "==> 启动服务"
docker compose up -d

echo "==> 放行防火墙端口（如有 ufw / firewalld）"
if command -v ufw >/dev/null 2>&1 && ufw status | grep -q active; then
  ufw allow 21115:21119/tcp && ufw allow 21116/udp
elif command -v firewall-cmd >/dev/null 2>&1 && firewall-cmd --state >/dev/null 2>&1; then
  firewall-cmd --permanent --add-port=21115-21119/tcp --add-port=21116/udp && firewall-cmd --reload
fi

for i in $(seq 1 30); do
  [ -s data/id_ed25519.pub ] && break
  sleep 1
done

IP=$(curl -fsS https://api.ipify.org || hostname -I | awk '{print $1}')
echo
echo "================ 部署完成 ================"
echo "服务器地址 (YB_SERVER): $IP"
echo "服务器公钥 (YB_KEY):    $(cat data/id_ed25519.pub)"
echo "=========================================="
echo "别忘了在云服务商的安全组里放行：TCP 21115-21119，UDP 21116"

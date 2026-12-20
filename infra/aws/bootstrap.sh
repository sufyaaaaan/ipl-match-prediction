#!/usr/bin/env bash
# Runs ON the EC2 instance (Ubuntu 24.04), either as cloud-init user data or by hand over SSH.
# Installs Docker Engine + the Compose plugin, clones the public repo and starts the platform.
set -euo pipefail

REPO="${REPO:-https://github.com/sufyaaaaan/ipl-match-prediction.git}"
BRANCH="${BRANCH:-main}"
APP_USER="${APP_USER:-ubuntu}"
APP_DIR="/home/${APP_USER}/ipl-match-prediction"

export DEBIAN_FRONTEND=noninteractive
apt-get update -y
apt-get install -y ca-certificates curl git gnupg
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
chmod a+r /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
  > /etc/apt/sources.list.d/docker.list
apt-get update -y
apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
systemctl enable --now docker
usermod -aG docker "$APP_USER"

# Small instances need swap to build the Angular bundle and the Python image.
if ! swapon --show | grep -q .; then
  fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile
  echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

sudo -u "$APP_USER" git clone --branch "$BRANCH" "$REPO" "$APP_DIR" || sudo -u "$APP_USER" git -C "$APP_DIR" pull --ff-only
# Ubuntu AMIs require IMDSv2 (token-based instance metadata); plain GETs return 401.
IMDS_TOKEN="$(curl -fsS --max-time 5 -X PUT -H 'X-aws-ec2-metadata-token-ttl-seconds: 120' http://169.254.169.254/latest/api/token || true)"
PUBLIC_IP="$(curl -fsS --max-time 5 -H "X-aws-ec2-metadata-token: ${IMDS_TOKEN}" http://169.254.169.254/latest/meta-data/public-ipv4 || true)"
cat > "$APP_DIR/.env" <<ENV
COMPOSE_FILE=compose.yaml:compose.prod.yaml
IMAGE_TAG=1.0.0
CORS_ORIGINS=http://${PUBLIC_IP:-localhost},http://localhost
ENV
chown "$APP_USER":"$APP_USER" "$APP_DIR/.env"
cd "$APP_DIR"
sudo -u "$APP_USER" -H sg docker -c "docker compose up -d --build --wait"
echo "Deployed. Open http://${PUBLIC_IP:-<public-ip>}/"

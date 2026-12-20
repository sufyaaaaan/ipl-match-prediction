# AWS EC2 deployment runbook

Target: one Ubuntu 24.04 EC2 instance running the whole Docker Compose stack, reachable at `http://<public-ip>/`.

## Design
| Item | Choice |
|---|---|
| Instance | `t3.small` (2 vCPU, 2 GiB) + 20 GiB gp3, Ubuntu 24.04 LTS; 2 GiB swapfile added for image builds |
| Access | SSH with an EC2 key pair (`.pem` stays on your machine, never in git) |
| Software | Docker Engine + Compose plugin installed from Docker's apt repository by `bootstrap.sh` |
| Compose | `COMPOSE_FILE=compose.yaml:compose.prod.yaml` -> only nginx publishes port 80; PHP (8080) and Flask (5100) bind to 127.0.0.1 |
| Security group | inbound **22/tcp from your IP only**, **80/tcp and 443/tcp from 0.0.0.0/0**, nothing else; all outbound |

## Option A - AWS CLI (scripted)
```bash
aws configure                                   # your own IAM credentials, never committed
KEY_NAME=<your-key-pair-name> REGION=<region> ./infra/aws/provision.sh
```
Wait ~10 minutes (user data installs Docker, clones the repo, builds three images), then open the printed URL.

## Option B - Console (manual)
1. EC2 -> Launch instance: Ubuntu 24.04, `t3.small`, your key pair, 20 GiB gp3.
2. Security group: SSH (22) source *My IP*; HTTP (80) and HTTPS (443) source *Anywhere*.
3. Advanced details -> User data: paste [`bootstrap.sh`](bootstrap.sh). Launch.
4. Or SSH in and run it by hand: `curl -fsSL https://raw.githubusercontent.com/sufyaaaaan/ipl-match-prediction/main/infra/aws/bootstrap.sh | sudo bash`.

## Verify (take these screenshots/outputs for the README)
```bash
ssh -i <key>.pem ubuntu@<public-ip> 'cd ipl-match-prediction && docker compose ps'
curl -s http://<public-ip>/api/health            # {"status":"ok","service":"php-backend",...}
tests/e2e/e2e.sh http://<public-ip> http://<public-ip>   # full E2E suite against the live host
```
Console screenshots needed: instance details (type, region, public IPv4), Security group **Inbound rules**, and the live site in a browser.

## Ansible against the EC2 containers
```bash
cd ansible && DOCKER_HOST=ssh://ubuntu@<public-ip> ansible-playbook install_monitoring.yml
```

## Continuous deployment (optional)
Repository variable `DEPLOY_ENABLED=true` and secrets `EC2_HOST`, `EC2_USER`, `EC2_SSH_KEY` enable the `deploy` job in
`integration-e2e.yml`. It `needs: e2e`, so a failed assertion blocks the deployment.

## Cost and teardown
A running `t3.small` costs money. When finished: `aws ec2 terminate-instances --instance-ids <id>` and delete the security group.

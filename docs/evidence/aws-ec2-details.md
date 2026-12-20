# AWS EC2 deployment record

Created from AWS CloudShell in the account console (region **ap-southeast-2, Sydney**) with `infra/aws/provision.sh`;
the values below are what the script printed and what `ssh` / `docker compose ps` reported afterwards
(see [ec2-host.txt](ec2-host.txt)).

| Item | Value |
|---|---|
| Instance ID | `i-0fac4e3b4c5bc5f86` |
| Type / OS | `t3.small` (2 vCPU, 2 GiB RAM + 2 GiB swap), Ubuntu 24.04 LTS, 20 GiB gp3 |
| Public IPv4 | `16.178.119.197` (no Elastic IP: it changes if the instance is stopped) |
| Key pair | `my-first-ec2-key` (private key kept off GitHub; `*.pem` is git-ignored) |
| Docker | Engine 29.10.2, Compose plugin v5.8.1 (installed by `bootstrap.sh`) |
| Security group | `ipl-research-sg` = `sg-044e51eafdbc47fb5` |
| Live URL | http://16.178.119.197/ (API: http://16.178.119.197/api/health) |

## Security group inbound rules (least privilege)
| Port | Source | Purpose |
|---|---|---|
| 22/tcp | `72.255.23.7/32` (the operator's address only) | SSH |
| 80/tcp | `0.0.0.0/0` | HTTP (nginx front door) |
| 443/tcp | `0.0.0.0/0` | HTTPS (reserved, no certificate installed yet) |

No other inbound rule exists. Defence in depth: `compose.prod.yaml` binds the PHP (8080) and Flask (5100) ports to `127.0.0.1`, and
[ec2-closed-ports.txt](ec2-closed-ports.txt) shows both give no response from the internet while port 80 returns 200.

## Verification run against the public address
* `ORIGIN=http://16.178.119.197 tests/e2e/e2e.sh http://16.178.119.197 http://16.178.119.197` -> **33/33 checks passed**
  ([e2e-aws-run.txt](e2e-aws-run.txt)).
* Ansible over `DOCKER_HOST=ssh://ubuntu@16.178.119.197`: first run `changed=1` per container
  ([run 1](../ansible_ec2_run1.txt)), second run `changed=0` ([run 2](../ansible_ec2_run2.txt)).
* The live page was opened in a browser and showed the sign-in screen with the badge "php-backend online - 240 catalog records".
  Headless Chrome on the author's Mac blocks this IP address client-side, so no automated screenshot file exists: capture one
  (and the console's instance and Security Group pages) in your own browser for the submission.

## Defects found by deploying
1. The first E2E run against EC2 scored 31/33: the bootstrap script read the instance's public IP with plain metadata calls, which Ubuntu's
   IMDSv2-only AMI rejects, so `CORS_ORIGINS` contained only `localhost`. Fixed on the server and in `infra/aws/bootstrap.sh`
   (token-based metadata request); the rerun passed 33/33.
2. `provision.sh` would open SSH to the *CloudShell* egress IP, not the operator's. It now accepts `MY_IP=...`
   (this deployment passed the operator's address).

## Cost / teardown
A running `t3.small` is billed hourly. To remove everything:
`aws ec2 terminate-instances --instance-ids i-0fac4e3b4c5bc5f86` then delete security group `sg-044e51eafdbc47fb5`.

#!/usr/bin/env bash
# Provision the EC2 instance and a least-privilege security group with the AWS CLI.
# Prerequisites: `aws configure` (or SSO) for YOUR account, and an existing EC2 key pair.
#
#   KEY_NAME=my-first-ec2-key REGION=us-east-1 ./infra/aws/provision.sh
#
# Inbound rules created: SSH 22 from your current public IP only, HTTP 80 (and 443) from anywhere.
set -euo pipefail

: "${KEY_NAME:?set KEY_NAME to an existing EC2 key pair name}"
REGION="${REGION:-us-east-1}"
INSTANCE_TYPE="${INSTANCE_TYPE:-t3.small}"
SG_NAME="${SG_NAME:-ipl-research-sg}"
export AWS_DEFAULT_REGION="$REGION"

# SSH is opened to MY_IP only. Pass your own address when running from CloudShell
# (its egress IP is not yours):  MY_IP=<your public ip> ./infra/aws/provision.sh
MY_IP="${MY_IP:-$(curl -fsS https://checkip.amazonaws.com | tr -d '\n')}"
VPC_ID="$(aws ec2 describe-vpcs --filters Name=isDefault,Values=true --query 'Vpcs[0].VpcId' --output text)"

SG_ID="$(aws ec2 describe-security-groups --filters Name=group-name,Values="$SG_NAME" Name=vpc-id,Values="$VPC_ID" \
          --query 'SecurityGroups[0].GroupId' --output text 2>/dev/null || true)"
if [ -z "$SG_ID" ] || [ "$SG_ID" = "None" ]; then
  SG_ID="$(aws ec2 create-security-group --group-name "$SG_NAME" --vpc-id "$VPC_ID" \
            --description "IPL research stack: SSH from operator, public HTTP" --query GroupId --output text)"
  aws ec2 authorize-security-group-ingress --group-id "$SG_ID" --protocol tcp --port 22  --cidr "${MY_IP}/32"
  aws ec2 authorize-security-group-ingress --group-id "$SG_ID" --protocol tcp --port 80  --cidr 0.0.0.0/0
  aws ec2 authorize-security-group-ingress --group-id "$SG_ID" --protocol tcp --port 443 --cidr 0.0.0.0/0
fi

AMI_ID="$(aws ssm get-parameter --name /aws/service/canonical/ubuntu/server/24.04/stable/current/amd64/hvm/ebs-gp3/ami-id \
           --query Parameter.Value --output text)"

INSTANCE_ID="$(aws ec2 run-instances --image-id "$AMI_ID" --instance-type "$INSTANCE_TYPE" --key-name "$KEY_NAME" \
  --security-group-ids "$SG_ID" --user-data "file://$(dirname "$0")/bootstrap.sh" \
  --block-device-mappings 'DeviceName=/dev/sda1,Ebs={VolumeSize=20,VolumeType=gp3}' \
  --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=ipl-research}]' \
  --query 'Instances[0].InstanceId' --output text)"
aws ec2 wait instance-running --instance-ids "$INSTANCE_ID"
IP="$(aws ec2 describe-instances --instance-ids "$INSTANCE_ID" --query 'Reservations[0].Instances[0].PublicIpAddress' --output text)"

echo "Instance:        $INSTANCE_ID ($INSTANCE_TYPE, $REGION)"
echo "Security group:  $SG_ID  (22 from ${MY_IP}/32, 80/443 from the internet)"
echo "Public IPv4:     $IP"
echo "The bootstrap script is installing Docker and starting the stack (about 8-12 minutes)."
echo "Then open:       http://$IP/"

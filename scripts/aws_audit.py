#!/usr/bin/env python3
"""Audit the active AWS account/region for billable resources (EC2, EBS, ECR)."""

import sys
import boto3
from botocore.exceptions import BotoCoreError, ClientError

def main() -> int:
    try:
        # 1. Initialize AWS session from active AWS_PROFILE / AWS_REGION
        session = boto3.Session()
        region = session.region_name or "us-east-1"
        
        sts = session.client("sts")
        identity = sts.get_caller_identity()
        account_id = identity["Account"]
        
        print(f"🔍 Auditing AWS Account: {account_id} | Region: {region}")
        print("-" * 60)
        
        warnings = 0
        
        # 2. Check for Running or Stopped EC2 Instaces
        ec2 = session.client("ec2", region_name=region)
        reservations = ec2.describe_instances(
            Filters=[{"Name": "instance-state-name", "Values": ["pending", "running", "stopping", "stopped"]}]
        )["Reservations"]
        
        instances = [inst for res in reservations for inst in res["Instances"]]
        if instances:
            warnings += len(instances)
            print(f"⚠️  EC2 Instances Found ({len(instances)}):")
            for inst in instances:
                name = next((t["Value"] for t in inst.get("Tags", []) if t["Key"] == "Name"), "unnamed")
                print(f"   - {inst['InstanceId']} ({name}) | {inst['InstanceType']} | {inst['State']['Name']}")
        else:
            print("✅ EC2 Instances: 0 active")
            
        # 3. Check for Unattached EBS Volumes
        volumes = ec2.describe_volumes(
            Filters=[{"Name": "status", "Values": ["available"]}]
        )["Volumes"]
        
        if volumes:
            warnings += len(volumes)
            print(f"⚠️  Unattached EBS Volumes Found ({len(volumes)}):")
            for vol in volumes:
                print(f"   - {vol['VolumeId']} | {vol['Size']} GiB | {vol['VolumeType']}")
        else:
            print("✅ Unattached EBS Volumes: 0")
            
        # 4. Check for ECR Repositories
        ecr = session.client("ecr", region_name=region)
        repos = ecr.describe_repositories()["repositories"]
        if repos:
            warnings += len(repos)
            print(f"⚠️ ECR Repositories Found ({len(repos)}):")
            for repo in repos:
                print(f"   - {repo['repositoryName']}")
        else:
            print("✅ ECR Repositories: 0")
            
        print("-" * 60)
        if warnings:
            print(f"🚨 Audit finished with {warnings} active resource(s) to review.")
            return 1
        
        print("🎉 Clean account! 0 active billable lab resources found.")
        return 0
    
    except (BotoCoreError, ClientError) as err:
        print(f"❌ AWS API Error: {err}", file=sys.stderr)
        return 2
    
if __name__ == "__main__":
    sys.exit(main())
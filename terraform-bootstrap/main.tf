
terraform {
  required_version = ">= 1.16.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}

# Automatically uses the region from your active AWS_PROFILE / AWS_DEFAULT_REGION
provider "aws" {}

# Query the active AWS account ID and region dynamically
data "aws_caller_identity" "current" {}
data "aws_region" "current" {}

# S3 Bucket for Terraform Remote State (unique per AWS Account ID)
resource "aws_s3_bucket" "terraform_state" {
  bucket        = "opsticket-tf-state-${data.aws_caller_identity.current.account_id}"
  force_destroy = false
}

# Enable Versioning (allow state rollback if state is ever corrupted)
resource "aws_s3_bucket_versioning" "terraform_state" {
  bucket = aws_s3_bucket.terraform_state.id

  versioning_configuration {
    status = "Enabled"
  }
}

# Server-side Encryption (explicit AES256 at rest)
resource "aws_s3_bucket_server_side_encryption_configuration" "terraform_state" {
  bucket = aws_s3_bucket.terraform_state.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

# Block All Public Access (explicit drift protection)
resource "aws_s3_bucket_public_access_block" "terraform_state" {
  bucket = aws_s3_bucket.terraform_state.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# Outputs needed for terraform/provider.tf and GitHub Actions Secrets
output "s3_bucket_name" {
  value = aws_s3_bucket.terraform_state.id
}

output "aws_region" {
  value = data.aws_region.current.region
}
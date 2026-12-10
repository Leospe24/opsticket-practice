terraform {
  required_version = ">= 1.16.0"

  # S3 backend terraform state
  backend "s3" {
    bucket       = "opsticket-tf-state-676320381319"
    key          = "opsticket/terraform.tfstate"
    region       = "eu-north-1"
    use_lockfile = true
    encrypt      = true
  }

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}

# Dynamic AWS lookups (auto-detect region & AZs from active AWS_PROFILE / AWS_REGION)
data "aws_region" "current" {}

data "aws_availability_zones" "available" {
  state = "available"
}

provider "aws" {
  default_tags {
    tags = {
      Project   = "opsticket"
      ManagedBy = "Terraform"
    }
  }
}
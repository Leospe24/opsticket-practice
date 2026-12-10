# 03 — Portable Multi-Account Terraform Design & Python `boto3` AWS Cost Auditor

This guide documents how we upgraded `terraform-bootstrap/` and `terraform/` to work dynamically across **any AWS Account & Region**, how all **3 AWS CLI authentication methods** work in `~/.aws/config`, and how our **Python `boto3` Cost Auditor (`scripts/aws_audit.py`)** guards against leftover billable resources.

---

## 1. Portable Multi-Account Terraform Architecture

When migrating `OpsTicket` from Account A (`977308214565` / `us-east-1`) to Account B (`676320381319` / `eu-north-1` with active `$100` Free Plan credits), we redesigned our Terraform code so switching to **any** future AWS account or region only requires updating **2 strings** in `backend "s3"` + **1 GitHub Secret (`AWS_ROLE_ARN`)**.

### A. Explicit 4-Block S3 Standard & Dynamic Naming (`terraform-bootstrap/main.tf`)
* **Empty `provider "aws" {}`:** Automatically inherits the region from your exported `AWS_PROFILE` (`eu-north-1`, `us-east-1`, etc.).
* **Dynamic Account-Unique Bucket Name:**
  ```hcl
  data "aws_caller_identity" "current" {}
  data "aws_region" "current" {}

  resource "aws_s3_bucket" "terraform_state" {
    bucket        = "opsticket-tf-state-${data.aws_caller_identity.current.account_id}"
    force_destroy = false
  }
  ```
  Automatically names the bucket `opsticket-tf-state-676320381319` with zero naming collisions across accounts!
* **Explicit 4-Block Security Standard (Not Relying Silently on AWS Defaults):**
  1. `aws_s3_bucket` (`force_destroy = false`)
  2. `aws_s3_bucket_versioning` (`status = "Enabled"`)
  3. `aws_s3_bucket_server_side_encryption_configuration` (`sse_algorithm = "AES256"`)
  4. `aws_s3_bucket_public_access_block` (all 4 `= true`)
  * *Why explicit?* Enables Terraform **drift detection** if someone manually changes a bucket setting in the AWS Console and satisfies offline IaC security scanners.
* **Removed DynamoDB Table (`use_lockfile = true`):** Modern Terraform (`>= 1.10` / `1.16`) writes native `.tflock` lock files directly inside S3 using conditional writes, eliminating the need for a separate `aws_dynamodb_table`.

### B. Dynamic Region, Availability Zones & `default_tags` (`terraform/`)
* **Why `backend "s3"` MUST keep literal `bucket` & `region` strings:** Terraform reads `backend "s3"` during `terraform init` *before* evaluating `data` blocks or variables, so variables/references are forbidden inside `backend {}`.
* **Dynamic Lookups in `terraform/provider.tf`:**
  ```hcl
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
  ```
  * **`vpc.tf`:** Uses `availability_zone = data.aws_availability_zones.available.names[0]` (auto-picks `eu-north-1a`, `us-east-1a`, etc.).
  * **`ec2.tf`:** Uses `--region ${data.aws_region.current.region}` inside `user_data` for ECR login (note: `eu-north-1` is a Nitro-only region supporting `t3.micro`/`t3.small`, not `t2.micro`).
  * **`outputs.tf`:** Dedicated minimal output file containing only `website_url` (needed by humans and `.github/workflows/deploy.yml`).
  * **`default_tags`:** Automatically stamps `Project = "opsticket"` and `ManagedBy = "Terraform"` onto every AWS resource for cost tracking and ownership visibility.

---

## 2. All 3 Modern AWS CLI Authentication Methods (`~/.aws/config`)

Every profile lives side-by-side inside `~/.aws/config`, and `export AWS_PROFILE=...` scopes credentials strictly to the **current terminal tab**:

| Profile Type | Auth Method | Terminal Activation Commands |
| :--- | :--- | :--- |
| **Classic IAM User** (`devops-admin`) | Static Access Keys (`~/.aws/credentials`) | `export AWS_PROFILE="devops-admin"` |
| **IAM Identity Center / SSO** (`auditor-admin`) | Temporary SSO Token (`~/.aws/sso/cache/`) | `aws sso login --profile auditor-admin && export AWS_PROFILE="auditor-admin"` |
| **Modern Browser / Builder Login** (`builder-lab`) | Temporary STS Role Token (`~/.aws/login/cache/`, CLI `v2.32+`) | `aws login --profile builder-lab && export AWS_PROFILE="builder-lab"` |

> **Golden Habit:** Always run **`aws sts get-caller-identity`** immediately after switching profiles and before running `terraform apply` or `terraform destroy`!

---

## 3. Python `boto3` AWS Cost & Zombie-Resource Auditor (`scripts/aws_audit.py`)

### Plain-English Purpose
`scripts/aws_audit.py` acts as an **Automated Night Watchman for AWS Billing**. It reads your active `AWS_PROFILE` (or GitHub Actions OIDC session), inspects the 3 most common sources of surprise lab bills—**EC2 instances**, **unattached (`available`) EBS volumes**, and **ECR repositories**—and returns structured Linux exit codes:
* **`Exit code 0`:** Clean account (`0` active billable lab resources).
* **`Exit code 1`:** Warning (`1+` active resources found for review).
* **`Exit code 2`:** AWS authentication or API error (`BotoCoreError` / `ClientError`).

### Local Setup & Execution (Using Isolated Python `.venv`)
```bash
# 1. Create and activate local virtual environment (.venv/ is in .gitignore)
python3 -m venv .venv
source .venv/bin/activate

# 2. Install boto3 + botocore[crt] (awscrt required for 'aws login' credential provider)
pip install boto3 "botocore[crt]"

# 3. Activate AWS profile and run the audit
export AWS_PROFILE=builder-lab
python3 scripts/aws_audit.py
echo "Exit code: $?"
```

### Key Python Patterns Practiced
* **`boto3.Session()`:** Automatically resolves credentials and region from `AWS_PROFILE` / `AWS_REGION` / OIDC without hardcoding secrets.
* **List Comprehension (`[inst for res in reservations for inst in res["Instances"]]`):** Flattens AWS's nested `Reservations -> Instances` response structure.
* **Safe Tag Lookup (`next((t["Value"] for t in inst.get("Tags", []) if t["Key"] == "Name"), "unnamed")`):** Safely extracts an EC2 instance's `Name` tag without crashing on untagged instances.
* **`if __name__ == "__main__": sys.exit(main())`:** Ensures the script only executes when run directly and passes clean exit codes (`0`/`1`/`2`) to Bash or GitHub Actions.

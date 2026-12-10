/**
 * Enterprise RAG Platform — AWS Infrastructure (Terraform)
 *
 * IMPORTANT: This configuration creates paid AWS resources.
 * Run 'terraform plan' and review before 'terraform apply'.
 *
 * Modules:
 *   - VPC with public/private subnets
 *   - RDS PostgreSQL
 *   - ElastiCache Redis
 *   - ECS Fargate cluster
 *   - S3 for document storage
 *   - ECR for container images
 *   - Application Load Balancer
 *   - CloudWatch logging
 */

terraform {
  required_version = ">= 1.9"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }

  backend "s3" {
    bucket = "enterprise-rag-terraform-state"
    key    = "prod/terraform.tfstate"
    region = "us-east-1"
  }
}

provider "aws" {
  region = var.aws_region
}

# ── Variables ─────────────────────────────────────────────

variable "aws_region"       { default = "us-east-1" }
variable "environment"      { default = "production" }
variable "db_password"      { sensitive = true }
variable "jwt_secret_key"   { sensitive = true }
variable "app_secret_key"   { sensitive = true }

locals {
  prefix = "enterprise-rag-${var.environment}"
  common_tags = {
    Project     = "enterprise-rag"
    Environment = var.environment
    ManagedBy   = "terraform"
  }
}

# ── VPC ───────────────────────────────────────────────────

module "vpc" {
  source  = "terraform-aws-modules/vpc/aws"
  version = "~> 5.0"

  name = "${local.prefix}-vpc"
  cidr = "10.0.0.0/16"

  azs             = ["${var.aws_region}a", "${var.aws_region}b"]
  private_subnets = ["10.0.1.0/24", "10.0.2.0/24"]
  public_subnets  = ["10.0.101.0/24", "10.0.102.0/24"]

  enable_nat_gateway = true
  single_nat_gateway = true  # cost saving; use false for HA

  tags = local.common_tags
}

# ── ECR ───────────────────────────────────────────────────

resource "aws_ecr_repository" "api" {
  name                 = "${local.prefix}-api"
  image_tag_mutability = "MUTABLE"
  tags                 = local.common_tags

  image_scanning_configuration {
    scan_on_push = true
  }
}

resource "aws_ecr_repository" "frontend" {
  name                 = "${local.prefix}-frontend"
  image_tag_mutability = "MUTABLE"
  tags                 = local.common_tags
}

# ── S3 ────────────────────────────────────────────────────

resource "aws_s3_bucket" "documents" {
  bucket = "${local.prefix}-documents-${data.aws_caller_identity.current.account_id}"
  tags   = local.common_tags
}

resource "aws_s3_bucket_versioning" "documents" {
  bucket = aws_s3_bucket.documents.id
  versioning_configuration { status = "Enabled" }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "documents" {
  bucket = aws_s3_bucket.documents.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "aws:kms"
    }
  }
}

data "aws_caller_identity" "current" {}

# ── RDS PostgreSQL ────────────────────────────────────────

resource "aws_db_subnet_group" "main" {
  name       = "${local.prefix}-db-subnet"
  subnet_ids = module.vpc.private_subnets
  tags       = local.common_tags
}

resource "aws_security_group" "rds" {
  name   = "${local.prefix}-rds-sg"
  vpc_id = module.vpc.vpc_id

  ingress {
    from_port   = 5432
    to_port     = 5432
    protocol    = "tcp"
    cidr_blocks = [module.vpc.vpc_cidr_block]
  }
  tags = local.common_tags
}

resource "aws_db_instance" "postgres" {
  identifier           = "${local.prefix}-postgres"
  engine               = "postgres"
  engine_version       = "16.3"
  instance_class       = "db.t3.medium"
  allocated_storage    = 50
  storage_encrypted    = true
  db_name              = "enterprise_rag"
  username             = "postgres"
  password             = var.db_password
  db_subnet_group_name = aws_db_subnet_group.main.name
  vpc_security_group_ids = [aws_security_group.rds.id]
  skip_final_snapshot  = false
  final_snapshot_identifier = "${local.prefix}-final-snapshot"
  backup_retention_period = 7
  deletion_protection  = true
  tags                 = local.common_tags
}

# ── ElastiCache Redis ─────────────────────────────────────

resource "aws_elasticache_subnet_group" "main" {
  name       = "${local.prefix}-redis-subnet"
  subnet_ids = module.vpc.private_subnets
}

resource "aws_security_group" "redis" {
  name   = "${local.prefix}-redis-sg"
  vpc_id = module.vpc.vpc_id

  ingress {
    from_port   = 6379
    to_port     = 6379
    protocol    = "tcp"
    cidr_blocks = [module.vpc.vpc_cidr_block]
  }
  tags = local.common_tags
}

resource "aws_elasticache_replication_group" "redis" {
  replication_group_id       = "${local.prefix}-redis"
  description                = "Enterprise RAG Redis cluster"
  node_type                  = "cache.t3.micro"
  port                       = 6379
  num_cache_clusters         = 1
  subnet_group_name          = aws_elasticache_subnet_group.main.name
  security_group_ids         = [aws_security_group.redis.id]
  at_rest_encryption_enabled = true
  transit_encryption_enabled = true
  tags                       = local.common_tags
}

# ── ECS Cluster ───────────────────────────────────────────

resource "aws_ecs_cluster" "main" {
  name = "${local.prefix}-cluster"

  setting {
    name  = "containerInsights"
    value = "enabled"
  }

  tags = local.common_tags
}

# ── Outputs ───────────────────────────────────────────────

output "api_ecr_url"   { value = aws_ecr_repository.api.repository_url }
output "web_ecr_url"   { value = aws_ecr_repository.frontend.repository_url }
output "s3_bucket"     { value = aws_s3_bucket.documents.bucket }
output "db_endpoint"   { value = aws_db_instance.postgres.endpoint }
output "redis_endpoint" { value = aws_elasticache_replication_group.redis.primary_endpoint_address }
output "ecs_cluster"   { value = aws_ecs_cluster.main.name }

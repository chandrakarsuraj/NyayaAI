variable "project_name" {
  description = "Project name"
  type        = string
  default     = "scoutai"
}

variable "environment" {
  description = "Deployment environment"
  type        = string
  default     = "dev"
}

variable "aws_region" {
  description = "AWS deployment region"
  type        = string
  default     = "ap-south-1"
}
variable "vpc_id" {
  type    = string
  default = "vpc-0623a6091a5907076"
}

variable "lambda_subnet_ids" {
  type = list(string)

  default = [
    "subnet-0a14fc2a7b068a416",
    "subnet-086b80570f5d8b762",
    "subnet-0363246fbb6ce03f2"
  ]
}

variable "rds_security_group_id" {
  type    = string
  default = "sg-021bda651a4396fcc"
}
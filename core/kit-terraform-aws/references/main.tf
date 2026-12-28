terraform {
  required_version = "~> 1.17"

  # バケット名などは書かず、terraform init -backend-config=backend.hcl で渡す
  backend "s3" {}

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}

provider "aws" {
  region = "ap-northeast-1"
}

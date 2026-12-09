variable "bootstrap_artifact_s3_key" {
  description = "Key of the zip, in this account's Lambda artifact bucket, that the zip API function is created from. It must already exist when the function is created; the module ignores it afterwards because the deploy workflow publishes the code. Staging names a content-hash key the zip build uploaded; production names the bootstrap.zip key the deploy workflow seeds."
  type        = string

  validation {
    condition     = can(regex("^lambda/webbpulse-portfolio-api/[A-Za-z0-9._-]+\\.zip$", var.bootstrap_artifact_s3_key))
    error_message = "bootstrap_artifact_s3_key must be a zip under lambda/webbpulse-portfolio-api/, the prefix the zip build uploads to."
  }
}

locals {
  lambda_artifact_bucket_name = "webbpulse-lambda-artifacts-${data.aws_caller_identity.current.account_id}-${var.aws_region}"
}

module "api_lambda" {
  source  = "terraform.webbpulse.com/WebbPulse/platform-modules/aws//modules/lambda-api"
  version = "~> 2.46"

  name = local.prefix

  code_delivery = "ci"

  artifact = {
    s3_bucket = local.lambda_artifact_bucket_name
    s3_key    = var.bootstrap_artifact_s3_key
  }

  memory_size = 1024
  timeout     = 15

  web_adapter_readiness_check_path = "/"

  environment_variables = merge(local.lambda_shared_environment, {
    SERVICE_NAME = "webbpulse-portfolio-public"
  })

  api_role = {
    inline_policies = {
      public-runtime = local.lambda_domain_runtime_policies["public"]
    }
  }

  log_retention_days    = 7
  log_format            = "JSON"
  application_log_level = "INFO"
  system_log_level      = "INFO"

  tracing_mode = "Active"

  lambda_permission_statement_id = "AllowAPIGatewayInvokeLive-api"
}

resource "aws_iam_role_policy" "github_actions_api_lambda_deploy" {
  name   = "lambda-api-deploy"
  role   = module.github_actions_role.role_name
  policy = module.api_lambda.deploy_policy_json
}

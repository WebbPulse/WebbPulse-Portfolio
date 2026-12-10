locals {
  github_actions_e2e_statements = [
    {
      sid = "E2EReadGatewayRoutes"
      actions = [
        "apigateway:GET",
      ]
      resources = [
        module.api.api_arn,
        "${module.api.api_arn}/*",
      ]
    },
    {
      sid       = "E2EReadAccessLog"
      actions   = ["logs:FilterLogEvents"]
      resources = [module.api.access_log_group_arn, "${module.api.access_log_group_arn}:*"]
    },
  ]
}

locals {
  lambda_artifact_bucket_arn = "arn:aws:s3:::webbpulse-lambda-artifacts-${data.aws_caller_identity.current.account_id}-${var.aws_region}"

  github_actions_lambda_artifact_statements = [
    {
      sid       = "LambdaArtifactList"
      actions   = ["s3:ListBucket"]
      resources = [local.lambda_artifact_bucket_arn]
    },
    {
      sid       = "LambdaArtifactReadWrite"
      actions   = ["s3:GetObject", "s3:PutObject"]
      resources = ["${local.lambda_artifact_bucket_arn}/lambda/*"]
    },
  ]
}

module "github_actions_role" {
  source  = "terraform.webbpulse.com/WebbPulse/platform-modules/aws//modules/github-actions-role"
  version = "2.57.0"

  role_name = "${local.prefix}-github-actions-deploy"

  subjects = [
    "repo:WebbPulse@185014056/WebbPulse-Portfolio@1029410045:environment:${var.environment}",
  ]

  policy_statements = concat([
    {
      actions   = ["lambda:InvokeFunction"]
      resources = [module.api_lambda.alias_arn]
    },
  ], flatten(module.staging_access_gate[*].ci_reader_policy_statements), local.github_actions_e2e_statements, local.github_actions_lambda_artifact_statements)

  codeartifact_read = {}

  spa_deploy = {
    bucket_arns       = [module.frontend.bucket_arn]
    distribution_arns = [module.frontend.distribution_arn]
  }
}

module "github_actions_ci_role" {
  source  = "terraform.webbpulse.com/WebbPulse/platform-modules/aws//modules/github-actions-role"
  version = "2.57.0"

  role_name        = "${local.prefix}-github-actions-ci"
  role_description = "Read-only CodeArtifact access for pull request CI in WebbPulse/WebbPulse-Portfolio. Deploy permissions live on the separate github-actions-deploy role."

  create_oidc_provider = false
  oidc_provider_arn    = module.github_actions_role.oidc_provider_arn

  subjects = [
    "repo:WebbPulse@185014056/WebbPulse-Portfolio@1029410045:pull_request",
    "repo:WebbPulse@185014056/WebbPulse-Portfolio@1029410045:ref:refs/heads/staging",
    "repo:WebbPulse@185014056/WebbPulse-Portfolio@1029410045:ref:refs/heads/main",
  ]

  codeartifact_read = {}
}

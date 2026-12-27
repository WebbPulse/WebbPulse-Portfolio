module "github_actions_role" {
  source  = "terraform.webbpulse.com/WebbPulse/platform-modules/aws//modules/github-actions-role"
  version = "2.89.0"

  role_name = "${local.prefix}-github-actions-deploy"

  subjects = [
    "repo:WebbPulse@185014056/WebbPulse-Portfolio@1029410045:environment:${var.environment}",
  ]

  policy_statements = concat([
    {
      actions   = ["lambda:InvokeFunction"]
      resources = [var.environment == "staging" ? "${module.api_lambda.function_arn}:*" : module.api_lambda.alias_arn]
    },
  ], flatten(module.staging_access_gate[*].ci_reader_policy_statements), module.api.e2e_reader_policy_statements)

  codeartifact_read = {}

  lambda_artifact_upload = {}

  spa_deploy = {
    bucket_arns       = [module.frontend.bucket_arn]
    distribution_arns = [module.frontend.distribution_arn]
  }
}

module "github_actions_ci_role" {
  source  = "terraform.webbpulse.com/WebbPulse/platform-modules/aws//modules/github-actions-role"
  version = "2.89.0"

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

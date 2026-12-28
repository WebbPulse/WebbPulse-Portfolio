output "aws_account_id" {
  description = "AWS account ID Terraform is deploying into"
  value       = data.aws_caller_identity.current.account_id
}

output "aws_region" {
  description = "AWS region being deployed to"
  value       = data.aws_region.current.region
}

output "webbpulse_zone_id" {
  description = "Route53 hosted zone ID of the parent zone (webbpulse.com)"
  value       = var.route53_zone_id
}

output "staging_zone_name_servers" {
  description = "Name servers of the staging child zone, null in production or when custom domains are disabled"
  value       = module.staging_dns.name_servers
}

output "frontend_url" {
  description = "Public frontend URL"
  value       = local.frontend_url
}

output "cloudfront_distribution_id" {
  description = "CloudFront distribution ID, used by CI/CD to invalidate the cache after deploys"
  value       = module.frontend.distribution_id
}

output "frontend_bucket" {
  description = "S3 bucket name for frontend asset uploads"
  value       = module.frontend.bucket_name
}

output "backend_url" {
  description = "Public API base URL (custom domain when enabled, otherwise the HTTP API endpoint)"
  value       = local.api_url
}

output "frontend_api_base_url" {
  description = "Base URL the frontend build must call, set as the API_BASE_URL GitHub environment variable"
  value       = local.frontend_api_url
}

output "api_gateway_url" {
  description = "Default HTTP API endpoint for the Lambda backend"
  value       = module.api.api_endpoint
}

output "api_id" {
  description = "Id of the HTTP API, set as the API_ID GitHub environment variable so the e2e suite can read the deployed route keys"
  value       = module.api.api_id
}

output "api_access_log_group_name" {
  description = "Name of the HTTP API access log group, set as the API_ACCESS_LOG_GROUP GitHub environment variable so the e2e suite can prove which route key served a request"
  value       = module.api.access_log_group_name
}

output "api_custom_domain" {
  description = "Regional target hostname of the API Gateway custom domain, null when custom domains are disabled"
  value       = module.api.custom_domain_target_domain_name
}

output "dynamodb_table_names" {
  description = "DynamoDB table names keyed by entity"
  value       = module.dynamodb.table_names
}

output "staging_access_gate_hosted_ui" {
  description = "Cognito hosted UI base URL of the staging access gate, null when the gate is off"
  value       = one(module.staging_access_gate[*].hosted_ui_domain)
}

output "staging_access_gate_user_pool_id" {
  description = "Cognito user pool id of the staging access gate, null when the gate is off"
  value       = one(module.staging_access_gate[*].user_pool_id)
}

output "github_actions_ci_role_arn" {
  description = "ARN of the read-only CodeArtifact role pull request CI assumes, set as the CI_AWS_ROLE_ARN repository variable"
  value       = module.github_actions_ci_role.role_arn
}

output "e2e_gate_signing_key_ssm_parameter_name" {
  description = "SSM SecureString holding the gate's CloudFront cookie signing key, set as the E2E_GATE_SIGNING_KEY_SSM_PARAMETER environment variable. Null when the gate is off"
  value       = one(module.staging_access_gate[*].signing_key_ssm_parameter_name)
}

output "e2e_gate_key_pair_id" {
  description = "CloudFront public key id the gate trusts, set as the E2E_GATE_KEY_PAIR_ID environment variable. Null when the gate is off"
  value       = one(module.staging_access_gate[*].signing_key_pair_id)
}

output "e2e_gate_key_pair_id_ssm_parameter_name" {
  description = "SSM String parameter holding the CloudFront public key id the gate trusts, rewritten in the same apply that rotates the signing key, so shared e2e reads the id beside the key instead of the hand-set E2E_GATE_KEY_PAIR_ID variable. Null when the gate is off"
  value       = one(module.staging_access_gate[*].signing_key_pair_id_ssm_parameter_name)
}

output "e2e_gate_cookie_domain" {
  description = "Domain the gate's signed cookies are scoped to, set as the E2E_GATE_COOKIE_DOMAIN environment variable. Null when the gate is off"
  value       = one(module.staging_access_gate[*].cookie_domain)
}

output "deploy_targets" {
  description = "Function name to the aliases the deploy moves; its terraform output -json value is set as the LAMBDA_DEPLOY_TARGETS GitHub environment variable the shared lambda-api-deploy workflow reads"
  value       = module.api_lambda.deploy_targets
}

output "lambda_canary" {
  description = "The lambda-api module's canary output as JSON, null when canary deployments are off. Set as the LAMBDA_CANARY GitHub environment variable, which the shared lambda-api-deploy workflow reads through canary-variable to shift the live alias through CodeDeploy instead of update-alias"
  value       = module.api_lambda.canary == null ? null : jsonencode(module.api_lambda.canary)
}

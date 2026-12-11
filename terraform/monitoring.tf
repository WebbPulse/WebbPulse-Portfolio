locals {
  production_alarms = var.environment == "production"
}

module "alarms" {
  source  = "terraform.webbpulse.com/WebbPulse/platform-modules/aws//modules/api-alarms"
  version = "2.75.0"

  name_prefix         = local.prefix
  notification_emails = ["tyler@webbpulse.com"]

  http_api_id    = module.api.api_id
  api_5xx_period = local.production_alarms ? 300 : 60

  alarms = {
    api_5xx                  = true
    lambda_account_errors    = local.production_alarms
    lambda_account_throttles = local.production_alarms
  }
}

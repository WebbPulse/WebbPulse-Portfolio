module "frontend" {
  source  = "terraform.webbpulse.com/WebbPulse/platform-modules/aws//modules/spa-frontend"
  version = "2.89.0"

  name = "${local.prefix}-frontend"

  aliases             = local.custom_domains_enabled ? [local.domain] : []
  acm_certificate_arn = module.site_certificate.certificate_arn

  cache_mode            = "forwarded_values"
  error_caching_min_ttl = 10
  not_found_page_path   = "/404.html"

  index_cache_mode     = "policies"
  index_cache_policies = { cache_policy_id = "658327ea-f89d-4fab-a63d-7e88639e58f6" }

  viewer_request_function = {
    domain         = local.domain
    canonical_host = "none"
  }

  security_headers = {
    content_security_policy = {
      mode        = "enforce"
      connect_src = ["https://${local.api_host}"]
    }
  }

  access_gate = local.staging_gate_enabled ? module.staging_access_gate[0].spa_frontend_access_gate : null

  create_dns_records = false
}

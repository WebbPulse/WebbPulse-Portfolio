locals {
  lambda_domains = {
    public = {
      memory      = 256
      tables      = ["public-cache"]
      read_tables = []
    }
  }

  lambda_dynamodb_access = {
    read_write = distinct(flatten([
      for domain in values(local.lambda_domains) : [for table in domain.tables : module.dynamodb.table_arns[table]]
    ]))
    read_only = distinct(flatten([
      for domain in values(local.lambda_domains) : [for table in domain.read_tables : module.dynamodb.table_arns[table]]
    ]))
  }

  lambda_shared_environment = {
    DYNAMODB_TABLE_PREFIX = local.prefix
    ENVIRONMENT           = var.environment
    CORS_ORIGINS          = local.cors_origins
    LOG_LEVEL             = "INFO"

    WEBBPULSE_OTEL_SAMPLE_RATIO        = var.environment == "production" ? "0.1" : "1.0"
    OTEL_EXPORTER_OTLP_TRACES_ENDPOINT = "https://xray.${var.aws_region}.amazonaws.com/v1/traces"
  }
}

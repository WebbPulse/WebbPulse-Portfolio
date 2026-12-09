locals {
  lambda_domains = {
    public = {
      memory      = 256
      tables      = ["public-cache"]
      read_tables = []
    }
  }

  dynamodb_write_actions = [
    "dynamodb:GetItem",
    "dynamodb:PutItem",
    "dynamodb:UpdateItem",
    "dynamodb:DeleteItem",
    "dynamodb:Query",
    "dynamodb:Scan",
    "dynamodb:BatchGetItem",
    "dynamodb:BatchWriteItem",
    "dynamodb:TransactWriteItems",
    "dynamodb:TransactGetItems",
    "dynamodb:DescribeTable",
    "dynamodb:ConditionCheckItem",
  ]

  dynamodb_read_actions = [
    "dynamodb:GetItem",
    "dynamodb:Query",
    "dynamodb:Scan",
    "dynamodb:BatchGetItem",
    "dynamodb:DescribeTable",
  ]

  lambda_domain_write_arns = {
    for name, domain in local.lambda_domains : name => flatten([
      for table in domain.tables : [
        module.dynamodb.table_arns[table],
        "${module.dynamodb.table_arns[table]}/index/*",
      ]
    ])
  }

  lambda_domain_read_arns = {
    for name, domain in local.lambda_domains : name => flatten([
      for table in domain.read_tables : [
        module.dynamodb.table_arns[table],
        "${module.dynamodb.table_arns[table]}/index/*",
      ]
    ])
  }

  lambda_domain_runtime_policies = {
    for name, domain in local.lambda_domains : name => jsonencode({
      Version = "2012-10-17"
      Statement = concat(
        length(local.lambda_domain_write_arns[name]) > 0 ? [
          {
            Sid      = "ReadWriteOwnTables"
            Effect   = "Allow"
            Action   = local.dynamodb_write_actions
            Resource = local.lambda_domain_write_arns[name]
          },
        ] : [],
        length(local.lambda_domain_read_arns[name]) > 0 ? [
          {
            Sid      = "ReadSharedTables"
            Effect   = "Allow"
            Action   = local.dynamodb_read_actions
            Resource = local.lambda_domain_read_arns[name]
          },
        ] : [],
      )
    })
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

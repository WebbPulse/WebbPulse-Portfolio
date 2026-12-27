locals {
  dynamodb_table_specs = jsondecode(file("${path.module}/dynamodb_tables.json"))

  dynamodb_tables = {
    for name, spec in local.dynamodb_table_specs :
    name => merge(spec, {
      point_in_time_recovery = false
    })
  }
}

module "dynamodb" {
  source  = "terraform.webbpulse.com/WebbPulse/platform-modules/aws//modules/dynamodb-tables"
  version = "2.89.0"

  name_prefix = local.prefix
  tables      = local.dynamodb_tables

  point_in_time_recovery = true
  deletion_protection    = var.environment == "production"
}

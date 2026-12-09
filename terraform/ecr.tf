module "registry" {
  source  = "terraform.webbpulse.com/WebbPulse/platform-modules/aws//modules/ecr-repository"
  version = "~> 2.46"

  name_prefix = local.prefix

  keep_last_tagged_images = 3

  force_delete = true

  repositories = {
    public = {}
  }
}

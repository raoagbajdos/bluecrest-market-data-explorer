terraform {
  required_version = "= 1.17.3"
  required_providers {
    azurerm = { source = "hashicorp/azurerm", version = "= 4.78.0" }
  }
  backend "azurerm" {}
}
# Explicit scope prevents a global CLI subscription from choosing the target.
provider "azurerm" {
  subscription_id = var.subscription_id
  tenant_id       = var.tenant_id
  features {}
}
variable "environment" {
  type = string
  validation {
    condition     = contains(["dev", "uat", "prod"], var.environment)
    error_message = "Select dev, uat or prod."
  }
}
variable "subscription_id" { type = string }
variable "tenant_id" { type = string }
variable "location" { type = string }
variable "kubernetes_version" { type = string }
variable "operator_group_ids" { type = list(string) }
variable "name_suffix" {
  type = string
  validation {
    condition     = can(regex("^[a-z0-9]{4,10}$", var.name_suffix))
    error_message = "Supply a reviewed globally unique alphanumeric suffix."
  }
}
module "platform" {
  source             = "./modules/platform"
  environment        = var.environment
  tenant_id          = var.tenant_id
  location           = var.location
  kubernetes_version = var.kubernetes_version
  operator_group_ids = var.operator_group_ids
  name_suffix        = var.name_suffix
}
output "AZURE_RESOURCE_GROUP" { value = module.platform.resource_group }
output "AZURE_AKS_NAME" { value = module.platform.cluster_name }
output "AZURE_CLUSTER_RESOURCE_ID" { value = module.platform.cluster_id }
output "AZURE_CONTAINER_REGISTRY_NAME" { value = module.platform.registry_name }
output "AZURE_CONTAINER_REGISTRY_ENDPOINT" { value = module.platform.registry_endpoint }

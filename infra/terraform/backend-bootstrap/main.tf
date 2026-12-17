# Separately owned shared state service. Never invoked by application down.
terraform {
  required_version = "= 1.17.3"
  required_providers { azurerm = { source = "hashicorp/azurerm", version = "= 4.78.0" } }
}
provider "azurerm" {
  subscription_id = var.subscription_id
  tenant_id       = var.tenant_id
  features {}
}
variable "subscription_id" { type = string }
variable "tenant_id" { type = string }
variable "location" { type = string }
variable "storage_account_name" { type = string }
variable "state_operator_object_id" { type = string }
resource "azurerm_resource_group" "state" {
  name     = "bluecrest-state-backend"
  location = var.location
  lifecycle { prevent_destroy = true }
}
resource "azurerm_storage_account" "state" {
  name                            = var.storage_account_name
  resource_group_name             = azurerm_resource_group.state.name
  location                        = var.location
  account_tier                    = "Standard"
  account_replication_type        = "LRS"
  shared_access_key_enabled       = false
  min_tls_version                 = "TLS1_2"
  allow_nested_items_to_be_public = false
  lifecycle { prevent_destroy = true }
}
resource "azurerm_storage_container" "state" {
  name                  = "tfstate"
  storage_account_id    = azurerm_storage_account.state.id
  container_access_type = "private"
  lifecycle { prevent_destroy = true }
}
resource "azurerm_role_assignment" "state_operator" {
  scope                = azurerm_storage_container.state.id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = var.state_operator_object_id
}

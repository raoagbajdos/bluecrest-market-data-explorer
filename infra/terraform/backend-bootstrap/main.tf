# Separately owned shared state service. Never invoked by application down.
terraform {
  required_version = "= 1.17.3"
  required_providers { azurerm = { source = "hashicorp/azurerm", version = "= 4.78.0" } }
}
provider "azurerm" {
  subscription_id     = var.subscription_id
  tenant_id           = var.tenant_id
  storage_use_azuread = true
  features {}
}
variable "subscription_id" { type = string }
variable "tenant_id" { type = string }
variable "location" { type = string }
variable "storage_account_name" { type = string }
variable "state_operator_object_id" { type = string }
# The separately reviewed backend owner supplies its existing private network.
variable "backend_subnet_id" { type = string }
variable "backend_virtual_network_id" { type = string }
resource "azurerm_resource_group" "state" {
  name     = "bluecrest-state-backend"
  location = var.location
  lifecycle { prevent_destroy = true }
}
resource "azurerm_storage_account" "state" {
  name                              = var.storage_account_name
  resource_group_name               = azurerm_resource_group.state.name
  location                          = var.location
  account_tier                      = "Standard"
  account_replication_type          = "ZRS"
  shared_access_key_enabled         = false
  public_network_access_enabled     = false
  default_to_oauth_authentication   = true
  infrastructure_encryption_enabled = true
  blob_properties {
    versioning_enabled = true
    delete_retention_policy { days = 7 }
    container_delete_retention_policy { days = 7 }
  }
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
  scope                = azurerm_storage_account.state.id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = var.state_operator_object_id
}

resource "azurerm_private_dns_zone" "state" {
  name                = "privatelink.blob.core.windows.net"
  resource_group_name = azurerm_resource_group.state.name
  lifecycle { prevent_destroy = true }
}
resource "azurerm_private_dns_zone_virtual_network_link" "state" {
  name                  = "state-backend"
  resource_group_name   = azurerm_resource_group.state.name
  private_dns_zone_name = azurerm_private_dns_zone.state.name
  virtual_network_id    = var.backend_virtual_network_id
  lifecycle { prevent_destroy = true }
}
resource "azurerm_private_endpoint" "state" {
  name                = "bluecrest-state-backend"
  resource_group_name = azurerm_resource_group.state.name
  location            = var.location
  subnet_id           = var.backend_subnet_id
  private_service_connection {
    name                           = "state"
    private_connection_resource_id = azurerm_storage_account.state.id
    subresource_names              = ["blob"]
    is_manual_connection           = false
  }
  private_dns_zone_group {
    name                 = "state"
    private_dns_zone_ids = [azurerm_private_dns_zone.state.id]
  }
  lifecycle { prevent_destroy = true }
}

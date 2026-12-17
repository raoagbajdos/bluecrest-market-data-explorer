terraform {
  required_providers {
    azurerm = { source = "hashicorp/azurerm", version = "= 4.78.0" }
  }
}
variable "environment" { type = string }
variable "tenant_id" { type = string }
variable "location" { type = string }
variable "kubernetes_version" { type = string }
variable "operator_group_ids" { type = list(string) }
variable "name_suffix" { type = string }
locals {
  name = "bluecrest-${var.environment}"
  # Separate clusters/networks, not namespaces impersonating environments.
  index = index(["dev", "uat", "prod"], var.environment) + 40
  tags  = { owner = "azd-bluecrest-demo", environment = var.environment, application = "bluecrest-market-explorer", infra_owner = "terraform" }
}
resource "azurerm_resource_group" "environment" {
  name     = local.name
  location = var.location
  tags     = local.tags
}
resource "azurerm_virtual_network" "environment" {
  name                = "${local.name}-vnet"
  location            = var.location
  resource_group_name = azurerm_resource_group.environment.name
  address_space       = ["10.${local.index}.0.0/16"]
  tags                = local.tags
}
resource "azurerm_subnet" "aks" {
  name                 = "aks"
  resource_group_name  = azurerm_resource_group.environment.name
  virtual_network_name = azurerm_virtual_network.environment.name
  address_prefixes     = ["10.${local.index}.0.0/22"]
}
resource "azurerm_subnet" "endpoints" {
  name                 = "private-endpoints"
  resource_group_name  = azurerm_resource_group.environment.name
  virtual_network_name = azurerm_virtual_network.environment.name
  address_prefixes     = ["10.${local.index}.4.0/24"]
}
resource "azurerm_container_registry" "application" {
  name                          = "bc${var.environment}${var.name_suffix}"
  location                      = var.location
  resource_group_name           = azurerm_resource_group.environment.name
  sku                           = "Premium"
  admin_enabled                 = false
  public_network_access_enabled = false
  data_endpoint_enabled         = true
  # New environments set the supported legacy flag explicitly. AzureRM4.78.0
  # replaces an existing ACR when this changes: review migration and preserve
  # promoted digests before any apply against an already-provisioned registry.
  zone_redundancy_enabled = true
  tags                    = local.tags
}
resource "azurerm_private_dns_zone" "registry" {
  name                = "privatelink.azurecr.io"
  resource_group_name = azurerm_resource_group.environment.name
}
resource "azurerm_private_dns_zone_virtual_network_link" "registry" {
  name                  = "registry"
  resource_group_name   = azurerm_resource_group.environment.name
  private_dns_zone_name = azurerm_private_dns_zone.registry.name
  virtual_network_id    = azurerm_virtual_network.environment.id
}
resource "azurerm_private_endpoint" "registry" {
  name                = "${local.name}-acr"
  location            = var.location
  resource_group_name = azurerm_resource_group.environment.name
  subnet_id           = azurerm_subnet.endpoints.id
  private_service_connection {
    name                           = "registry"
    private_connection_resource_id = azurerm_container_registry.application.id
    subresource_names              = ["registry"]
    is_manual_connection           = false
  }
  private_dns_zone_group {
    name                 = "registry"
    private_dns_zone_ids = [azurerm_private_dns_zone.registry.id]
  }
}
resource "azurerm_kubernetes_cluster" "environment" {
  name                              = "${local.name}-aks"
  location                          = var.location
  resource_group_name               = azurerm_resource_group.environment.name
  dns_prefix                        = local.name
  kubernetes_version                = var.kubernetes_version
  private_cluster_enabled           = true
  local_account_disabled            = true
  role_based_access_control_enabled = true
  oidc_issuer_enabled               = true
  workload_identity_enabled         = true
  azure_policy_enabled              = true
  automatic_upgrade_channel         = "patch"
  node_os_upgrade_channel           = "NodeImage"
  run_command_enabled               = false
  azure_active_directory_role_based_access_control {
    tenant_id              = var.tenant_id
    admin_group_object_ids = var.operator_group_ids
    azure_rbac_enabled     = true
  }
  identity { type = "SystemAssigned" }
  default_node_pool {
    name                    = "system"
    node_count              = 1
    vm_size                 = "Standard_D2s_v5"
    max_pods                = 50
    host_encryption_enabled = true
    vnet_subnet_id          = azurerm_subnet.aks.id
  }
  network_profile {
    network_plugin      = "azure"
    network_plugin_mode = "overlay"
    network_data_plane  = "cilium"
    network_policy      = "cilium"
    service_cidr        = "172.${local.index}.0.0/16"
    dns_service_ip      = "172.${local.index}.0.10"
    pod_cidr            = "192.168.0.0/16"
  }
  tags = local.tags
}
resource "azurerm_role_assignment" "image_pull" {
  scope                = azurerm_container_registry.application.id
  role_definition_name = "AcrPull"
  principal_id         = azurerm_kubernetes_cluster.environment.kubelet_identity[0].object_id
}
output "resource_group" { value = azurerm_resource_group.environment.name }
output "cluster_name" { value = azurerm_kubernetes_cluster.environment.name }
output "cluster_id" { value = azurerm_kubernetes_cluster.environment.id }
output "registry_name" { value = azurerm_container_registry.application.name }
output "registry_endpoint" { value = azurerm_container_registry.application.login_server }

resource "azurerm_network_security_group" "aks" {
  name                = "${local.name}-aks"
  location            = var.location
  resource_group_name = azurerm_resource_group.environment.name
  tags                = local.tags
}
resource "azurerm_network_security_group" "endpoints" {
  name                = "${local.name}-endpoints"
  location            = var.location
  resource_group_name = azurerm_resource_group.environment.name
  tags                = local.tags
}
resource "azurerm_subnet_network_security_group_association" "aks" {
  subnet_id                 = azurerm_subnet.aks.id
  network_security_group_id = azurerm_network_security_group.aks.id
}
resource "azurerm_subnet_network_security_group_association" "endpoints" {
  subnet_id                 = azurerm_subnet.endpoints.id
  network_security_group_id = azurerm_network_security_group.endpoints.id
}

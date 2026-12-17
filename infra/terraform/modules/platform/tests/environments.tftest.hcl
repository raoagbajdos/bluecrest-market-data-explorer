# Provider-mocked plans check module shape and policy, not Azure acceptance.
mock_provider "azurerm" {}
variables {
  tenant_id          = "11111111-1111-4111-8111-111111111111"
  location           = "uksouth"
  kubernetes_version = "1.35.0"
  operator_group_ids = ["22222222-2222-4222-8222-222222222222"]
  name_suffix        = "offline123"
}
run "dev" {
  command = plan
  # The mocked provider does not synthesize AKS's computed kubelet identity.
  # Target only policy-bearing resources; this excludes the AcrPull binding.
  plan_options {
    target = [azurerm_kubernetes_cluster.environment, azurerm_container_registry.application, azurerm_virtual_network.environment]
  }
  variables { environment = "dev" }
  assert {
    condition     = azurerm_container_registry.application.zone_redundancy_enabled && azurerm_container_registry.application.sku == "Premium"
    error_message = "Dev must explicitly retain Premium ACR zone redundancy."
  }
  assert {
    condition     = azurerm_resource_group.environment.name == "bluecrest-dev" && azurerm_virtual_network.environment.address_space == toset(["10.40.0.0/16"])
    error_message = "Dev resource/network identity changed."
  }
  assert {
    condition     = azurerm_kubernetes_cluster.environment.private_cluster_enabled && azurerm_kubernetes_cluster.environment.local_account_disabled && azurerm_kubernetes_cluster.environment.azure_active_directory_role_based_access_control[0].azure_rbac_enabled
    error_message = "Private Entra AKS is required."
  }
  assert {
    condition     = !azurerm_container_registry.application.admin_enabled && !azurerm_container_registry.application.public_network_access_enabled && azurerm_container_registry.application.sku == "Premium"
    error_message = "Registry must retain private endpoint support and no public/admin access."
  }
  assert {
    condition     = azurerm_kubernetes_cluster.environment.network_profile[0].network_data_plane == "cilium" && azurerm_kubernetes_cluster.environment.network_profile[0].network_plugin_mode == "overlay"
    error_message = "Azure CNI overlay/Cilium policy dataplane must be configured."
  }
}
run "uat" {
  command = plan
  # The mocked provider does not synthesize AKS's computed kubelet identity.
  # Target only policy-bearing resources; this excludes the AcrPull binding.
  plan_options {
    target = [azurerm_kubernetes_cluster.environment, azurerm_container_registry.application, azurerm_virtual_network.environment]
  }
  variables { environment = "uat" }
  assert {
    condition     = azurerm_container_registry.application.zone_redundancy_enabled && azurerm_container_registry.application.sku == "Premium"
    error_message = "UAT must explicitly retain Premium ACR zone redundancy."
  }
  assert {
    condition     = azurerm_resource_group.environment.name == "bluecrest-uat" && azurerm_virtual_network.environment.address_space == toset(["10.41.0.0/16"])
    error_message = "UAT must be a separate platform and network."
  }
}
run "prod" {
  command = plan
  # The mocked provider does not synthesize AKS's computed kubelet identity.
  # Target only policy-bearing resources; this excludes the AcrPull binding.
  plan_options {
    target = [azurerm_kubernetes_cluster.environment, azurerm_container_registry.application, azurerm_virtual_network.environment]
  }
  variables { environment = "prod" }
  assert {
    condition     = azurerm_container_registry.application.zone_redundancy_enabled && azurerm_container_registry.application.sku == "Premium"
    error_message = "Prod must explicitly retain Premium ACR zone redundancy."
  }
  assert {
    condition     = azurerm_resource_group.environment.name == "bluecrest-prod" && azurerm_virtual_network.environment.address_space == toset(["10.42.0.0/16"])
    error_message = "Prod must be a separate platform and network."
  }
}

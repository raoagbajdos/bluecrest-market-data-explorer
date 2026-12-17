param location string
@minLength(3)
param suffix string
param environmentName string
param kubernetesVersion string
param nodeVmSize string
var tags = { application: 'bluecrest-market-explorer', environment: environmentName, owner: 'azd-bluecrest-demo' }

resource registry 'Microsoft.ContainerRegistry/registries@2025-04-01' = {
  name: 'bc${suffix}'
  location: location
  tags: tags
  sku: { name: 'Basic' }
  properties: { adminUserEnabled: false }
}
resource aks 'Microsoft.ContainerService/managedClusters@2025-05-01' = {
  name: 'bluecrest-${suffix}'
  location: location
  tags: tags
  identity: { type: 'SystemAssigned' }
  sku: { name: 'Base', tier: 'Free' }
  properties: {
    dnsPrefix: 'bluecrest-${suffix}'
    kubernetesVersion: kubernetesVersion
    enableRBAC: true
    // Operator admin kubeconfig is isolated locally; never mounted into Streamlit.
    disableLocalAccounts: false
    agentPoolProfiles: [{ name: 'system', count: 1, vmSize: nodeVmSize, mode: 'System', osType: 'Linux', type: 'VirtualMachineScaleSets' }]
    networkProfile: { networkPlugin: 'azure', networkPluginMode: 'overlay', networkPolicy: 'azure', loadBalancerSku: 'standard' }
  }
}
resource pull 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(registry.id, aks.id, 'AcrPull')
  scope: registry
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '7f951dda-4ed3-4680-a7ca-43fe172d538d')
    principalId: aks.properties.identityProfile.kubeletidentity.objectId
    principalType: 'ServicePrincipal'
  }
}
output aksName string = aks.name
output registryName string = registry.name
output registryEndpoint string = registry.properties.loginServer

targetScope = 'subscription'

@minLength(3)
@maxLength(24)
param environmentName string
param location string
param kubernetesVersion string
param nodeVmSize string = 'Standard_D2s_v5'

// Explicit regional version selection avoids pretending one AKS version is universal.
resource group 'Microsoft.Resources/resourceGroups@2024-03-01' = {
  name: 'bluecrest-${environmentName}'
  location: location
  tags: { application: 'bluecrest-market-explorer', environment: environmentName, owner: 'azd-bluecrest-demo' }
}
module platform 'platform.bicep' = {
  name: 'bluecrest-platform'
  scope: group
  params: {
    location: location
    suffix: uniqueString(subscription().subscriptionId, environmentName)
    environmentName: environmentName
    kubernetesVersion: kubernetesVersion
    nodeVmSize: nodeVmSize
  }
}
output AZURE_RESOURCE_GROUP string = group.name
output AZURE_AKS_NAME string = platform.outputs.aksName
output AZURE_CONTAINER_REGISTRY_NAME string = platform.outputs.registryName
output AZURE_CONTAINER_REGISTRY_ENDPOINT string = platform.outputs.registryEndpoint

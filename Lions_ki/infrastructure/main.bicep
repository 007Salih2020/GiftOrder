// =============================================================================
// Gift Order App - minimal Azure Bicep template
//
// Provisions:
//   - App Service Plan (Linux, B1)
//   - App Service (Python 3.12) with system-assigned managed identity, HTTPS only
//   - Key Vault (RBAC) with the App Service identity granted Secrets User
//   - (Optional) Azure SQL server + database
//   - (Optional) Application Insights
//
// Deploy with:
//   az group create --name gift-order-rg --location westeurope
//   az deployment group create \
//     --resource-group gift-order-rg \
//     --template-file infrastructure/main.bicep \
//     --parameters appName=gift-order-app sqlAdminPassword='<strong-password>'
// =============================================================================

@description('Globally-unique name for the App Service.')
param appName string

@description('Azure region.')
param location string = resourceGroup().location

@description('Plan SKU. B1 is enough for small workloads; scale up as needed.')
param sku string = 'B1'

@description('Set to true to also create an Azure SQL Database.')
param deploySql bool = false

@description('Azure SQL admin login (only used when deploySql=true).')
param sqlAdminLogin string = 'giftadmin'

@description('Azure SQL admin password (only used when deploySql=true).')
@secure()
param sqlAdminPassword string = ''

@description('Set to true to also create an Application Insights resource.')
param deployAppInsights bool = false

var planName = '${appName}-plan'
var kvName = take(toLower(replace('${appName}-kv', '-', '')), 24)

resource plan 'Microsoft.Web/serverfarms@2023-12-01' = {
  name: planName
  location: location
  sku: {
    name: sku
  }
  kind: 'linux'
  properties: {
    reserved: true
  }
}

resource site 'Microsoft.Web/sites@2023-12-01' = {
  name: appName
  location: location
  kind: 'app,linux'
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    serverFarmId: plan.id
    httpsOnly: true
    siteConfig: {
      linuxFxVersion: 'PYTHON|3.12'
      ftpsState: 'Disabled'
      minTlsVersion: '1.2'
      http20Enabled: true
      appCommandLine: 'bash startup.sh'
      appSettings: [
        { name: 'APP_ENV', value: 'production' }
        { name: 'COOKIE_SECURE', value: 'true' }
        { name: 'ENABLE_HSTS', value: 'true' }
        { name: 'SCM_DO_BUILD_DURING_DEPLOYMENT', value: 'true' }
      ]
    }
  }
}

resource keyVault 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: kvName
  location: location
  properties: {
    tenantId: subscription().tenantId
    sku: {
      family: 'A'
      name: 'standard'
    }
    enableRbacAuthorization: true
    publicNetworkAccess: 'Enabled'
  }
}

// Grant the web app's managed identity "Key Vault Secrets User" so it can
// resolve @Microsoft.KeyVault(...) references in App Settings.
resource kvRoleAssignment 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(keyVault.id, site.id, 'kv-secrets-user')
  scope: keyVault
  properties: {
    principalId: site.identity.principalId
    principalType: 'ServicePrincipal'
    // Key Vault Secrets User role definition ID
    roleDefinitionId: subscriptionResourceId(
      'Microsoft.Authorization/roleDefinitions',
      '4633458b-17de-408a-b874-0445c86b69e6'
    )
  }
}

resource sqlServer 'Microsoft.Sql/servers@2023-08-01-preview' = if (deploySql) {
  name: '${appName}-sql'
  location: location
  properties: {
    administratorLogin: sqlAdminLogin
    administratorLoginPassword: sqlAdminPassword
    minimalTlsVersion: '1.2'
    publicNetworkAccess: 'Enabled'
  }
}

resource sqlDb 'Microsoft.Sql/servers/databases@2023-08-01-preview' = if (deploySql) {
  parent: sqlServer
  name: 'giftorders'
  location: location
  sku: {
    name: 'Basic'
    tier: 'Basic'
  }
}

resource appInsights 'Microsoft.Insights/components@2020-02-02' = if (deployAppInsights) {
  name: '${appName}-ai'
  location: location
  kind: 'web'
  properties: {
    Application_Type: 'web'
    publicNetworkAccessForIngestion: 'Enabled'
    publicNetworkAccessForQuery: 'Enabled'
  }
}

output appServiceName string = site.name
output appServiceUrl string = 'https://${site.properties.defaultHostName}'
output keyVaultName string = keyVault.name

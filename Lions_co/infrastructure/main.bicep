@description('Azure region for all resources.')
param location string = resourceGroup().location

@description('Globally unique Azure App Service web app name.')
param webAppName string = 'gift-order-app'

@description('App Service plan name.')
param appServicePlanName string = 'gift-order-plan'

@description('Application Insights resource name.')
param appInsightsName string = 'gift-order-insights'

@description('Globally unique Azure SQL Server name.')
param sqlServerName string = 'giftordersqlserver'

@description('Azure SQL database name.')
param sqlDatabaseName string = 'gift-order-db'

@description('Azure Key Vault name.')
param keyVaultName string = 'gift-order-kv'

@description('SQL administrator username.')
param sqlAdministratorLogin string = 'sqladminuser'

@secure()
@description('SQL administrator password.')
param sqlAdministratorPassword string

resource appServicePlan 'Microsoft.Web/serverfarms@2023-12-01' = {
  name: appServicePlanName
  location: location
  sku: {
    name: 'B1'
    tier: 'Basic'
  }
  kind: 'linux'
  properties: {
    reserved: true
  }
}

resource appInsights 'Microsoft.Insights/components@2020-02-02' = {
  name: appInsightsName
  location: location
  kind: 'web'
  properties: {
    Application_Type: 'web'
  }
}

resource sqlServer 'Microsoft.Sql/servers@2023-08-01-preview' = {
  name: sqlServerName
  location: location
  properties: {
    administratorLogin: sqlAdministratorLogin
    administratorLoginPassword: sqlAdministratorPassword
    version: '12.0'
    publicNetworkAccess: 'Enabled'
  }
}

resource sqlDatabase 'Microsoft.Sql/servers/databases@2023-08-01-preview' = {
  name: '${sqlServer.name}/${sqlDatabaseName}'
  location: location
  sku: {
    name: 'Basic'
    tier: 'Basic'
  }
  properties: {
    readScale: 'Disabled'
  }
}

resource keyVault 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: keyVaultName
  location: location
  properties: {
    tenantId: subscription().tenantId
    sku: {
      family: 'A'
      name: 'standard'
    }
    enableRbacAuthorization: true
    enabledForDeployment: false
    enabledForTemplateDeployment: false
    enabledForDiskEncryption: false
    publicNetworkAccess: 'Enabled'
    softDeleteRetentionInDays: 90
  }
}

resource webApp 'Microsoft.Web/sites@2023-12-01' = {
  name: webAppName
  location: location
  kind: 'app,linux'
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    serverFarmId: appServicePlan.id
    httpsOnly: true
    siteConfig: {
      linuxFxVersion: 'PYTHON|3.12'
      appSettings: [
        {
          name: 'APP_NAME'
          value: 'Gift Order App'
        }
        {
          name: 'APP_ENV'
          value: 'production'
        }
        {
          name: 'BASE_URL'
          value: 'https://${webAppName}.azurewebsites.net'
        }
        {
          name: 'DATABASE_URL'
          value: 'mssql+pyodbc://<user>:<password>@${sqlServer.name}.database.windows.net:1433/${sqlDatabaseName}?driver=ODBC+Driver+18+for+SQL+Server&Encrypt=yes&TrustServerCertificate=no&Connection+Timeout=30'
        }
        {
          name: 'APPLICATIONINSIGHTS_CONNECTION_STRING'
          value: appInsights.properties.ConnectionString
        }
      ]
      alwaysOn: true
      ftpsState: 'Disabled'
      minTlsVersion: '1.2'
    }
  }
}

output webAppHostname string = webApp.properties.defaultHostName
output managedIdentityPrincipalId string = webApp.identity.principalId
output sqlServerFullyQualifiedDomainName string = sqlServer.properties.fullyQualifiedDomainName

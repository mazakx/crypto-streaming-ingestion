data "azurerm_databricks_access_connector" "reader" {
  name                = "id-databricks-sramedallion"
  resource_group_name = "rg-sra"
}

resource "azurerm_role_assignment" "databricks_reader" {
  scope                = azurerm_eventhub.trades.id
  role_definition_name = "Azure Event Hubs Data Receiver"
  principal_id         = data.azurerm_databricks_access_connector.reader.identity[0].principal_id
  principal_type       = "ServicePrincipal"
}

data "azurerm_databricks_workspace" "sra" {
  name                = "dbw-sra"
  resource_group_name = "rg-sra"
}

resource "databricks_credential" "reader" {
  name    = "cred-sra-services"
  purpose = "SERVICE"

  azure_managed_identity {
    access_connector_id = data.azurerm_databricks_access_connector.reader.id
  }

  depends_on = [azurerm_role_assignment.databricks_reader]
}

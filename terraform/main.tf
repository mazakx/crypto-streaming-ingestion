resource "azurerm_resource_group" "stream" {
  name     = "rg-crypto-stream"
  location = data.azurerm_virtual_network.workspace.location
}

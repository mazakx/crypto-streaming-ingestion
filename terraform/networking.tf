data "azurerm_virtual_network" "workspace" {
  name                = "vnet-sra"
  resource_group_name = "rg-sra"
}

data "azurerm_subnet" "endpoint" {
  name                 = "snet-sra-pl"
  virtual_network_name = data.azurerm_virtual_network.workspace.name
  resource_group_name  = data.azurerm_virtual_network.workspace.resource_group_name
}

resource "azurerm_private_dns_zone" "stream" {
  name                = "privatelink.servicebus.windows.net"
  resource_group_name = azurerm_resource_group.stream.name
}

resource "azurerm_private_dns_zone_virtual_network_link" "workspace" {
  name                  = "link-crypto-sra"
  resource_group_name   = azurerm_resource_group.stream.name
  private_dns_zone_name = azurerm_private_dns_zone.stream.name
  virtual_network_id    = data.azurerm_virtual_network.workspace.id
  registration_enabled  = false
}

resource "azurerm_private_endpoint" "stream" {
  name                = "pe-crypto-eventhubs"
  location            = azurerm_resource_group.stream.location
  resource_group_name = azurerm_resource_group.stream.name
  subnet_id           = data.azurerm_subnet.endpoint.id
  private_service_connection {
    name                           = "psc-crypto"
    private_connection_resource_id = azurerm_eventhub_namespace.stream.id
    subresource_names              = ["namespace"]
    is_manual_connection           = false
  }
  private_dns_zone_group {
    name                 = "default"
    private_dns_zone_ids = [azurerm_private_dns_zone.stream.id]
  }
}

resource "azurerm_eventhub_namespace" "stream" {
  name                          = "evh-crypto-${substr(sha256(var.subscription_id), 0, 12)}"
  location                      = azurerm_resource_group.stream.location
  resource_group_name           = azurerm_resource_group.stream.name
  sku                           = "Standard"
  capacity                      = 1
  local_authentication_enabled  = false
  public_network_access_enabled = var.producer_ipv4 != null
  network_rulesets = [{
    default_action                 = "Deny"
    public_network_access_enabled  = var.producer_ipv4 != null
    trusted_service_access_enabled = false
    virtual_network_rule           = []
    ip_rule                        = var.producer_ipv4 == null ? [] : [{ ip_mask = var.producer_ipv4, action = "Allow" }]
  }]
}

resource "azurerm_eventhub" "trades" {
  name              = "coinbase-trades"
  namespace_id      = azurerm_eventhub_namespace.stream.id
  partition_count   = 2
  message_retention = 1
}

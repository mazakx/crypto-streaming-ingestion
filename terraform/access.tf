resource "azurerm_role_assignment" "access" {
  for_each = { for role, id in {
    "Azure Event Hubs Data Sender"   = var.sender_object_id
    "Azure Event Hubs Data Receiver" = var.receiver_object_id
  } : role => id if id != null }
  scope                = azurerm_eventhub.trades.id
  role_definition_name = each.key
  principal_id         = each.value
}

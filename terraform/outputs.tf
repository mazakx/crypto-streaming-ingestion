output "bootstrap_servers" { value = "${azurerm_eventhub_namespace.stream.name}.servicebus.windows.net:9093" }

output "topic" { value = azurerm_eventhub.trades.name }

output "private_ip" { value = azurerm_private_endpoint.stream.private_service_connection[0].private_ip_address }

output "reader_connector_id" {
  value = data.azurerm_databricks_access_connector.reader.id
}

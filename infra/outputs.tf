# TODO 4: the public URL of the app, used by the CI smoke test
output "app_url" {
  value = "https://${azurerm_container_app.api.ingress[0].fqdn}"
}

output "resource_group" {
  value = azurerm_resource_group.lab.name
}

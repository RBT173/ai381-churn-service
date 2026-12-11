# Lab 4: my Lab 3 deployment, described as code.

locals {
  # Every resource gets these tags (course rule: owner, course and lab on everything).
  tags = {
    owner  = var.owner
    course = "AI381"
    lab    = "lab4"
  }
}

# Resource group (worked example from the starter)
resource "azurerm_resource_group" "lab" {
  name     = "rg-${var.prefix}"
  location = var.location
  tags     = local.tags
}

# TODO 1: Log Analytics workspace for the Container Apps logs
resource "azurerm_log_analytics_workspace" "logs" {
  name                = "log-${var.prefix}"
  location            = azurerm_resource_group.lab.location
  resource_group_name = azurerm_resource_group.lab.name
  sku                 = "PerGB2018"
  retention_in_days   = 30
  tags                = local.tags
}

# TODO 2: Container Apps environment that sends its logs to the workspace
resource "azurerm_container_app_environment" "env" {
  name                       = "cae-${var.prefix}"
  location                   = azurerm_resource_group.lab.location
  resource_group_name        = azurerm_resource_group.lab.name
  log_analytics_workspace_id = azurerm_log_analytics_workspace.logs.id
  tags                       = local.tags

  # Azure adds this default profile by itself, so the code declares it too
  workload_profile {
    name                  = "Consumption"
    workload_profile_type = "Consumption"
  }
}

# TODO 3: the Container App running the image CI built in Lab 3
resource "azurerm_container_app" "api" {
  name                         = "ca-${var.prefix}"
  container_app_environment_id = azurerm_container_app_environment.env.id
  resource_group_name          = azurerm_resource_group.lab.name
  revision_mode                = "Single"
  workload_profile_name        = "Consumption"
  tags                         = local.tags

  template {
    min_replicas = var.min_replicas # 0 = scale to zero when idle
    max_replicas = 2

    container {
      name   = "api"
      image  = "${var.image}:${var.image_tag}"
      cpu    = 0.5
      memory = "1Gi"

      liveness_probe {
        transport = "HTTP"
        path      = "/health"
        port      = 8000
      }
    }
  }

  ingress {
    external_enabled = true
    target_port      = 8000

    traffic_weight {
      latest_revision = true
      percentage      = 100
    }
  }
}
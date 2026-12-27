terraform {
  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "4.7.0"
    }
  }
}

provider "docker" {}

resource "docker_network" "app" {
  name = "tasks-one"
}

resource "docker_container" "normalizer" {
  name  = "tasks-one-normalizer"
  image = "title-normalizer:local"
  networks_advanced {
    name = docker_network.app.name
  }
}

resource "docker_container" "api" {
  name  = "tasks-one-api"
  image = "tasks-api:local"
  env   = ["NORMALIZER_URL=http://${docker_container.normalizer.name}:5001"]
  ports {
    internal = 5000
    external = 8000
  }
  networks_advanced {
    name = docker_network.app.name
  }
}

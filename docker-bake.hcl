variable "COMPOSE_PROJECT_NAME" {
  default = "needle"
}

variable "TAG" {
  default = "latest"
}

variable "LLM" {
  default = "true"
}

variable "SITE_URL" {
  default = ""
}

group "default" {
  targets = ["backend", "frontend"]
}

target "backend" {
  context = "backend"
  args = {
    LLM = LLM
  }
  tags = ["${COMPOSE_PROJECT_NAME}-backend:${TAG}"]
  output = ["type=docker"]
}

target "frontend" {
  context = "frontend"
  args = {
    SITE_URL = SITE_URL
  }
  tags = ["${COMPOSE_PROJECT_NAME}-frontend:${TAG}"]
  output = ["type=docker"]
}

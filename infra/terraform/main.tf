# Site cloud NusaEdge (DigitalOcean, region Singapura). Setelah dibuat,
# server dikonfigurasi dengan playbook di infra/ansible.
# PERHATIAN: "terraform apply" membuat resource BERBAYAR.
terraform {
  required_version = ">= 1.7"
  required_providers {
    digitalocean = {
      source  = "digitalocean/digitalocean"
      version = "~> 2.40"
    }
  }
}

# Token dibaca dari environment variable DIGITALOCEAN_TOKEN, bukan dari file.
provider "digitalocean" {}

resource "digitalocean_ssh_key" "admin" {
  name       = "${var.name}-admin"
  public_key = var.ssh_public_key
}

resource "digitalocean_droplet" "edge" {
  name       = "${var.name}-edge"
  region     = var.region
  size       = var.size
  image      = "debian-13-x64"
  ssh_keys   = [digitalocean_ssh_key.admin.fingerprint]
  monitoring = true

  # User "deploy" dengan sudo, sesuai yang diharapkan playbook.
  user_data = <<-EOT
    #cloud-config
    users:
      - name: deploy
        shell: /bin/bash
        sudo: ALL=(ALL) NOPASSWD:ALL
        ssh_authorized_keys:
          - ${var.ssh_public_key}
    package_update: true
    packages: [python3, python3-apt]
  EOT
}

resource "digitalocean_firewall" "edge" {
  name        = "${var.name}-edge"
  droplet_ids = [digitalocean_droplet.edge.id]

  inbound_rule {
    protocol         = "tcp"
    port_range       = "22"
    source_addresses = var.admin_cidrs
  }

  inbound_rule {
    protocol         = "udp"
    port_range       = "51820"
    source_addresses = ["0.0.0.0/0"]
  }

  inbound_rule {
    protocol         = "tcp"
    port_range       = "80"
    source_addresses = ["0.0.0.0/0"]
  }

  inbound_rule {
    protocol         = "tcp"
    port_range       = "443"
    source_addresses = ["0.0.0.0/0"]
  }

  outbound_rule {
    protocol              = "tcp"
    port_range            = "1-65535"
    destination_addresses = ["0.0.0.0/0"]
  }

  outbound_rule {
    protocol              = "udp"
    port_range            = "1-65535"
    destination_addresses = ["0.0.0.0/0"]
  }
}

# Diuji dengan provider tiruan: tanpa akun cloud dan tanpa biaya.
mock_provider "digitalocean" {
  mock_resource "digitalocean_droplet" {
    defaults = {
      id           = "1001"
      ipv4_address = "203.0.113.50"
    }
  }
}

variables {
  ssh_public_key = "ssh-ed25519 AAAAexample admin@lab"
  admin_cidrs    = ["203.0.113.10/32"]
}

run "ssh_hanya_dari_admin" {
  command = apply

  assert {
    condition = alltrue([
      for r in digitalocean_firewall.edge.inbound_rule :
      toset(r.source_addresses) == toset(["203.0.113.10/32"]) if r.port_range == "22"
    ])
    error_message = "Port 22 harus dibatasi ke alamat admin."
  }

  assert {
    condition     = strcontains(output.ansible_inventory, "203.0.113.50")
    error_message = "Inventory Ansible harus memuat IP server."
  }
}

run "tolak_ssh_terbuka" {
  command = plan

  variables {
    admin_cidrs = ["0.0.0.0/0"]
  }

  expect_failures = [var.admin_cidrs]
}

run "tolak_kunci_privat" {
  command = plan

  variables {
    ssh_public_key = "-----BEGIN OPENSSH PRIVATE KEY-----"
  }

  expect_failures = [var.ssh_public_key]
}

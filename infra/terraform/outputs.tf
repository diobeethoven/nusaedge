output "edge_ip" {
  value = digitalocean_droplet.edge.ipv4_address
}

output "ansible_inventory" {
  description = "Simpan ke infra/ansible/inventory/vm.yml"
  value = yamlencode({
    all = {
      vars     = { ansible_user = "deploy" }
      children = { webservers = { hosts = { edge = { ansible_host = digitalocean_droplet.edge.ipv4_address } } } }
    }
  })
}

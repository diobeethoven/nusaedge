variable "name" {
  description = "Awalan nama resource"
  type        = string
  default     = "nusaedge"
}

variable "region" {
  type    = string
  default = "sgp1"
}

variable "size" {
  description = "Ukuran droplet (default paling kecil)"
  type        = string
  default     = "s-1vcpu-1gb"
}

variable "ssh_public_key" {
  description = "Kunci publik SSH admin"
  type        = string

  validation {
    condition     = startswith(var.ssh_public_key, "ssh-")
    error_message = "ssh_public_key harus berupa kunci PUBLIK (diawali ssh-)."
  }
}

variable "admin_cidrs" {
  description = "Alamat yang boleh SSH, misalnya [\"203.0.113.10/32\"]"
  type        = list(string)

  validation {
    condition = length(var.admin_cidrs) > 0 && alltrue([
      for c in var.admin_cidrs : can(cidrhost(c, 0)) && !endswith(c, "/0")
    ])
    error_message = "SSH tidak boleh dibuka ke seluruh internet."
  }
}

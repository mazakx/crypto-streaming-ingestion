variable "subscription_id" { type = string }

variable "producer_ipv4" {
  description = "Optional public IPv4 of the Mac's internet connection. Omit for private access only."
  type        = string
  default     = null
  validation {
    condition     = var.producer_ipv4 == null || can(cidrnetmask("${var.producer_ipv4}/32"))
    error_message = "Use one IPv4 address without a prefix."
  }
}

variable "sender_object_id" {
  type    = string
  default = null
}

variable "receiver_object_id" {
  type    = string
  default = null
}

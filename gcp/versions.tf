# Optional warehouse only. Disabled by default.
variable "create_warehouse" {
  type    = bool
  default = false
}
resource "google_bigquery_dataset" "research" {
  count                      = var.create_warehouse ? 1 : 0
  project                    = var.project_id
  dataset_id                 = "niyamgraph"
  location                   = "US"
  delete_contents_on_destroy = false
  lifecycle {
    prevent_destroy = true
  }
}

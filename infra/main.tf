# What the pipeline needs in Google Cloud: a bucket for the raw answers and a BigQuery dataset.

terraform {
  required_version = ">= 1.9"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 8.0"
    }
  }
}

variable "project" {
  type        = string
  description = "The id of your Google Cloud project"
}

provider "google" {
  project = var.project
}

resource "google_storage_bucket" "answers" {
  name                        = "${var.project}-marketintel"
  location                    = "US"
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = true # `terraform destroy` takes the answers with it

  # Each answer holds 100 trading days, so the newer ones soon cover everything in an old one.
  lifecycle_rule {
    condition {
      age = 90
    }
    action {
      type = "Delete"
    }
  }
}

resource "google_bigquery_dataset" "marketintel" {
  dataset_id                 = "marketintel"
  location                   = "US"
  delete_contents_on_destroy = true
}

# No partitions: BigQuery bills a query for at least 10 MB, and five rows a day stay far below that.
resource "google_bigquery_table" "prices" {
  dataset_id          = google_bigquery_dataset.marketintel.dataset_id
  table_id            = "prices"
  deletion_protection = false

  schema = jsonencode([
    { name = "symbol", type = "STRING", mode = "REQUIRED" },
    { name = "day", type = "DATE", mode = "REQUIRED" },
    { name = "close", type = "FLOAT", mode = "REQUIRED" },
  ])
}

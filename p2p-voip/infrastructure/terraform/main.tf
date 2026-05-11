terraform {
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
  }
}

provider "google" {
  credentials = file("credentials.json")
  project     = "healthy-system-468218-c8"
  region      = "us-central1"
}

resource "google_compute_instance" "signaling_server" {
  name         = "voip-signaling"
  machine_type = "e2-micro" # Always Free
  zone         = "us-central1-a"

  boot_disk {
    initialize_params {
      image = "ubuntu-os-cloud/ubuntu-2204-lts"
      size  = 30 # Always Free Limit
      type  = "pd-standard"
    }
  }

  network_interface {
    network = "default"
    access_config {
      // Assigns a Public IP
    }
  }

  tags = ["http-server", "peerjs"]
}

resource "google_compute_firewall" "voip_firewall" {
  name    = "allow-voip-signaling"
  network = "default"

  allow {
    protocol = "tcp"
    ports    = ["80", "9000"] # 9000 for PeerJS
  }

  source_ranges = ["0.0.0.0/0"]
  target_tags   = ["peerjs"]
}

output "vm_public_ip" {
  value = google_compute_instance.signaling_server.network_interface[0].access_config[0].nat_ip
}

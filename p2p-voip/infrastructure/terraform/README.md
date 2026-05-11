# Terraform Infrastructure for P2P VoIP Signaling Server

## Prerequisites

1. A Google Cloud Platform account with billing enabled
2. Terraform installed locally
3. A GCP service account key file (`credentials.json`)

## Setup

1. Place your GCP service account credentials in `credentials.json`
2. Update the `project` field in `main.tf` with your GCP project ID
3. Run the following commands:

```bash
terraform init
terraform plan
terraform apply
```

4. Note the `vm_public_ip` output -- you will need it for:
   - The Ansible inventory file
   - The Next.js environment variable `NEXT_PUBLIC_PEER_HOST`

## Resources Created

- **google_compute_instance.signaling_server**: An e2-micro VM (Always Free tier) running Ubuntu 22.04
- **google_compute_firewall.voip_firewall**: Firewall rule allowing TCP traffic on ports 80 and 9000

## Cleanup

```bash
terraform destroy
```

# Ansible Configuration for PeerJS Signaling Server

## Prerequisites

1. Ansible installed locally
2. SSH access to the VM created by Terraform
3. The VM's public IP address from Terraform output

## Setup

1. Update `inventory.ini` with the VM's public IP address
2. Run the playbook:

```bash
ansible-playbook -i inventory.ini setup.yml
```

## What It Does

- Creates a 2GB swap file (prevents crashes on 1GB RAM e2-micro)
- Installs Node.js and NPM
- Installs PeerJS server globally
- Configures PeerJS as a systemd service on port 9000
- Enables auto-restart on failure

## Verification

After running the playbook, verify PeerJS is running:

```bash
ssh ubuntu@YOUR_VM_IP "sudo systemctl status peerjs"
curl http://YOUR_VM_IP:9000/
```

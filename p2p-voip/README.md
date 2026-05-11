# P2P VoIP

A minimal, elegant peer-to-peer voice calling application built with Next.js, WebRTC, and PeerJS. Inspired by the Etheria design language.

## Architecture

```
Browser A <--WebRTC Audio--> Browser B
    |                           |
    +--- PeerJS Signaling ------+
         (GCP e2-micro VM)
```

- **Frontend**: Next.js 14 deployed on Vercel
- **Signaling**: PeerJS server on a GCP e2-micro VM (Always Free tier)
- **Audio Transport**: Direct peer-to-peer via WebRTC (uses Google STUN servers for NAT traversal)
- **Infrastructure**: Terraform for GCP provisioning, Ansible for server configuration

## Quick Start (Development)

```bash
cd p2p-voip
npm install
npm run dev
```

The development build uses the free public PeerJS cloud server (`0.peerjs.com`), so no infrastructure setup is needed for local testing.

## Production Deployment

### 1. Provision the Signaling Server

```bash
cd infrastructure/terraform
# Place your GCP service account credentials in credentials.json
terraform init
terraform apply
# Note the vm_public_ip output
```

### 2. Configure the Server

```bash
cd infrastructure/ansible
# Update inventory.ini with the VM IP
ansible-playbook -i inventory.ini setup.yml
```

### 3. Deploy the Frontend

Set the environment variable `NEXT_PUBLIC_PEER_HOST` to your VM's public IP, then deploy:

```bash
cd p2p-voip
npx vercel --prod
```

Or push to your Git repository and connect it to Vercel for automatic deployments.

## How It Works

1. Each user gets a unique Peer ID when they open the app
2. User A shares their Peer ID with User B (via any messaging channel)
3. User B enters User A's Peer ID and clicks "Start Call"
4. PeerJS handles WebRTC signaling through the signaling server
5. Once connected, audio streams directly between browsers (no server in the middle)

## Tech Stack

- **Next.js 14** (App Router)
- **TypeScript**
- **Tailwind CSS** (Etheria-inspired design)
- **PeerJS** (WebRTC abstraction)
- **Terraform** (GCP infrastructure)
- **Ansible** (Server configuration)

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `NEXT_PUBLIC_PEER_HOST` | PeerJS server hostname | `0.peerjs.com` |
| `NEXT_PUBLIC_PEER_PORT` | PeerJS server port | `443` |
| `NEXT_PUBLIC_PEER_PATH` | PeerJS server path | `/` |
| `NEXT_PUBLIC_PEER_SECURE` | Use HTTPS for signaling | `true` |

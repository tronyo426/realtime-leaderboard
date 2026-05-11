/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  env: {
    NEXT_PUBLIC_PEER_HOST: process.env.NEXT_PUBLIC_PEER_HOST || 'localhost',
    NEXT_PUBLIC_PEER_PORT: process.env.NEXT_PUBLIC_PEER_PORT || '9000',
    NEXT_PUBLIC_PEER_PATH: process.env.NEXT_PUBLIC_PEER_PATH || '/',
    NEXT_PUBLIC_PEER_SECURE: process.env.NEXT_PUBLIC_PEER_SECURE || 'false',
  },
};

module.exports = nextConfig;

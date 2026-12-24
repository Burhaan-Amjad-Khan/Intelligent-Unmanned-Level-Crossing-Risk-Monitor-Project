/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  webpack: (config, { isServer }) => {
    if (!isServer) {
      config.resolve.alias = {
        ...config.resolve.alias,
        "@tensorflow/tfjs-node": false,
        "@tensorflow/tfjs-node-gpu": false,
      };
    }
    return config;
  },
};
export default nextConfig;

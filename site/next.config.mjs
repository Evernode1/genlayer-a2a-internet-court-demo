/** @type {import('next').NextConfig} */
const nextConfig = {
  // Static export: the site is a single page with client-side live reads.
  // Deploys on Vercel as static files (Root Directory = site/).
  output: "export",
};

export default nextConfig;

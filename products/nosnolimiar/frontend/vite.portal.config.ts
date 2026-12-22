import path from "path";

import { createViteConfig } from "../../../seed/framework/frontend/vite.config.factory";

/**
 * "Entre Sessões", the patients' site: its own root, its own `index.html`, its own bundle (`dist-portal/`).
 *
 * The staff `@/` alias is REMOVED on purpose: an import of a staff page cannot resolve here, so it fails the build.
 * `assetsInlineLimit: 0` keeps every image and font a same-origin file: the host's CSP allows no `data:` source.
 */
const PORTAL_DEV_PORT = 8241;
const PORTAL_DEV_BACKEND = 8041;

export default createViteConfig({
  port: PORTAL_DEV_PORT,
  backendPort: PORTAL_DEV_BACKEND,
  extend: (config) => {
    const { "@": _staff, ...alias } = config.resolve!.alias as Record<string, string>;
    const productDir = process.cwd();
    return {
      ...config,
      root: path.join(productDir, "portal"),
      publicDir: path.join(productDir, "portal/public"),
      server: { ...config.server, proxy: { "/api": `http://localhost:${PORTAL_DEV_BACKEND}` } },
      build: { ...config.build, outDir: path.join(productDir, "dist-portal"), emptyOutDir: true, assetsInlineLimit: 0 },
      resolve: { ...config.resolve, alias },
    };
  },
});

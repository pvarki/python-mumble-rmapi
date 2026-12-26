import { federation } from "@module-federation/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// rmui loads `${shortname}-integration/remote-ui` from /ui/mumble/remoteEntry.js and shares these
// singletons with the remote, so the versions follow rmui's.
export default defineConfig({
  // Where the files are served. The federation runtime loads some chunks by absolute path, and on rmui's
  // origin "/assets" belongs to rmui.
  base: "/ui/mumble/",
  build: {
    target: "chrome89",
    rollupOptions: { preserveEntrySignatures: "exports-only" },
  },
  plugins: [
    federation({
      name: "mumble-integration",
      filename: "remoteEntry.js",
      exposes: { "./remote-ui": "./src/App.tsx" },
      shared: {
        react: { singleton: true },
        i18next: { singleton: true },
        "react-i18next": { singleton: true },
      },
      dts: false,
    }),
    react(),
  ],
  resolve: { alias: { "@": "/src" } },
});

import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  build: {
    rolldownOptions: {
      output: {
        codeSplitting: {
          groups: [
            {
              name: "vendor-react",
              test: /node_modules[\\/](react|react-dom|react-router)/,
            },
            {
              name: "vendor-supabase",
              test: /node_modules[\\/]@supabase/,
            },
            {
              name: "vendor-bootstrap",
              test: /node_modules[\\/]bootstrap/,
            },
          ],
        },
      },
    },
  },
});
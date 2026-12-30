import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  // GitHub repository is named "rag-with-explanation-".
  // For local development this base path is also safe.
  base: "/rag-with-explanation-/",
  plugins: [react()],
});

import { defineConfig } from "vite";
import react from "@vitejs/plugin-react-swc";
import tailwindcss from "@tailwindcss/vite";

// https://vite.dev/config/
export default defineConfig({
  envDir: "../",
  plugins: [react(), tailwindcss()],
  server: {
    host: true, // nasłuchuj na 0.0.0.0
    port: 5173, // możesz zmienić port
  },
});

/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        obsidian: {
          950: "#050811",
          900: "#0a0f1d",
          800: "#10182b",
          700: "#19243d",
        },
        telemetry: {
          cyan: "#22d3ee",
          blue: "#3b82f6",
          orange: "#f97316",
          emerald: "#10b981",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "sans-serif"],
        mono: ["JetBrains Mono", "Consolas", "monospace"],
      },
    },
  },
  plugins: [],
};

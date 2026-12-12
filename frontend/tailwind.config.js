/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "monospace"],
      },
      colors: {
        navy: {
          950: "#050914",
          900: "#091124",
          850: "#0d1730",
          800: "#121f3d",
          700: "#1b2e59",
        },
      },
      boxShadow: {
        glow: "0 0 24px -6px rgba(34, 211, 238, 0.25)",
        "glow-blue": "0 0 28px -6px rgba(59, 130, 246, 0.3)",
      },
    },
  },
  plugins: [],
};

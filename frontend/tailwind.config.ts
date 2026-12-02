import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./lib/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        ink: {
          950: "#0a0c0b",
          900: "#0e1110",
          850: "#121615",
          800: "#171c1a",
          700: "#202724",
          600: "#2b3430",
          500: "#3b4742",
        },
        mist: {
          100: "#eef2ef",
          200: "#d7dfdb",
          300: "#b6c2bc",
          400: "#8e9c95",
          500: "#6d7b74",
        },
        brass: {
          300: "#f0d59a",
          400: "#e6bd6d",
          500: "#d3a34c",
          600: "#a97b2f",
        },
        jade: {
          300: "#8fdcc4",
          400: "#5ec4a8",
          500: "#3aa88c",
          600: "#257c67",
        },
        coral: {
          400: "#f08a7c",
          500: "#d96b5d",
        },
      },
      fontFamily: {
        sans: [
          "Inter",
          "Segoe UI",
          "system-ui",
          "-apple-system",
          "sans-serif",
        ],
        khmer: [
          "Noto Sans Khmer",
          "Khmer UI",
          "Leelawadee UI",
          "Khmer OS",
          "sans-serif",
        ],
        mono: ["Cascadia Code", "Consolas", "monospace"],
      },
      keyframes: {
        "indeterminate": {
          "0%": { transform: "translateX(-100%)" },
          "100%": { transform: "translateX(300%)" },
        },
        "pulse-soft": {
          "0%, 100%": { opacity: "1" },
          "50%": { opacity: "0.45" },
        },
        "spin-slow": {
          to: { transform: "rotate(360deg)" },
        },
      },
      animation: {
        indeterminate: "indeterminate 1.4s ease-in-out infinite",
        "pulse-soft": "pulse-soft 2s ease-in-out infinite",
        "spin-slow": "spin-slow 1s linear infinite",
      },
    },
  },
  plugins: [],
};

export default config;

/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{js,jsx,ts,tsx}"],
  theme: {
    extend: {
      colors: {
        leaf: {
          50: "#eef9f0",
          100: "#d4f0da",
          400: "#49a65b",
          600: "#2f6f3c",
          800: "#174325"
        },
        soil: {
          100: "#efe4d8",
          300: "#c9ab8a",
          500: "#936847",
          700: "#5d3f2d"
        },
      },
      fontFamily: {
        heading: ["Poppins", "sans-serif"],
        body: ["Nunito", "sans-serif"],
      },
      boxShadow: {
        card: "0 8px 30px rgba(18, 65, 36, 0.18)"
      },
      keyframes: {
        rise: {
          "0%": { opacity: "0", transform: "translateY(18px)" },
          "100%": { opacity: "1", transform: "translateY(0)" }
        }
      },
      animation: {
        rise: "rise 500ms ease-out both"
      }
    },
  },
  plugins: [],
};

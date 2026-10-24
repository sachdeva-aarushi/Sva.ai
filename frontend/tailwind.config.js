/** @type {import('tailwindcss').Config} */
export default {
  darkMode: ["class"],
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    container: {
      center: true,
      padding: "2rem",
      screens: {
        "2xl": "1400px",
      },
    },
    extend: {
      colors: {
        canvas: "var(--canvas)",
        card: {
          DEFAULT: "var(--card-bg)",
          foreground: "var(--text-primary)",
        },
        border: "var(--border-color)",
        input: "var(--border-color)",
        ring: "var(--border-strong)",
        background: "var(--canvas)",
        foreground: "var(--text-primary)",
        primary: {
          DEFAULT: "var(--color-black)",
          foreground: "var(--color-white)",
        },
        secondary: {
          DEFAULT: "var(--color-grey-100)",
          foreground: "var(--text-primary)",
        },
        muted: {
          DEFAULT: "var(--color-grey-50)",
          foreground: "var(--text-muted)",
        },
        accent: {
          DEFAULT: "var(--color-grey-100)",
          foreground: "var(--text-primary)",
        },
        destructive: {
          DEFAULT: "var(--emergency-red)",
          foreground: "#ffffff",
        },
        grey: {
          50: "var(--color-grey-50)",
          100: "var(--color-grey-100)",
          200: "var(--color-grey-200)",
          300: "var(--color-grey-300)",
          400: "var(--color-grey-400)",
          500: "var(--color-grey-500)",
          600: "var(--color-grey-600)",
          700: "var(--color-grey-700)",
          800: "var(--color-grey-800)",
          900: "var(--color-grey-900)",
        },
      },
      borderRadius: {
        'bento-sm': "16px",
        'bento': "24px",
        'bento-lg': "32px",
      },
      fontFamily: {
        sans: ['Geist', 'Inter', 'Noto Sans Devanagari', 'Noto Sans Tamil', 'sans-serif'],
        serif: ['"Playfair Display"', 'Cormorant Garamond', 'Georgia', 'serif'],
      },
      boxShadow: {
        'bento': '0 1px 3px 0 rgba(0, 0, 0, 0.02), 0 2px 8px -2px rgba(0, 0, 0, 0.03)',
        'bento-hover': '0 4px 16px -2px rgba(0, 0, 0, 0.05)',
      },
    },
  },
  plugins: [],
}

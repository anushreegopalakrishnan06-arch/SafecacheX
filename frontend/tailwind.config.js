/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        brand: {
          50: '#f0fdfa',
          100: '#ccfbf1',
          500: '#14b8a6',
          600: '#0d9488',
          700: '#0f766e',
        },
        dark: {
          bg: '#0B0F17',
          card: '#111827',
          surface: '#1F2937',
          border: '#374151',
          text: '#F9FAFB',
          muted: '#9CA3AF',
        }
      }
    },
  },
  plugins: [],
}

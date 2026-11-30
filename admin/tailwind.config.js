/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{vue,js,ts}'],
  theme: {
    extend: {
      colors: {
        brand: { DEFAULT: '#0f766e', soft: '#ccfbf1', deep: '#115e59', glow: '#14b8a6' },
      },
      fontFamily: {
        display: ['Outfit', 'Cairo', 'sans-serif'],
        sans: ['Cairo', 'Outfit', 'sans-serif'],
      },
    },
  },
  plugins: [],
}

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
        slate: {
          850: '#1e293b',
        },
        'cyan-pulse': '#01b2b2',
        'midnight-grid': '#1f3fb3',
        'carbon-core': '#2e2e2e',
        'pure-signal': '#ffffff',
      }
    },
  },
  plugins: [],
}

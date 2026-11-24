/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        primary: {
          DEFAULT: '#166534', // Primary green
          hover: '#14532d',
          light: '#dcfce7',
        },
        action: {
          DEFAULT: '#22C55E', // Action green
          hover: '#16a34a',
        },
        accent: {
          DEFAULT: '#F97316', // Accent orange
          hover: '#ea580c',
          light: '#ffedd5',
        },
        app: {
          bg: '#F8FAF7',       // Main background
          card: '#FFFFFF',     // Card background
          text: '#17211B',     // Main text
          muted: '#64748B',    // Secondary text
          border: '#E5E7EB',   // Borders
        },
        status: {
          error: '#DC2626',
          warning: '#F59E0B',
          info: '#2563EB',
          success: '#166534',
        },
        bosch: {
          red: '#ED0007',
          darkred: '#A81C2B',
          purple: '#722055',
          navy: '#2B3088',
          blue: '#005691',
          cyan: '#007BC0',
          green: '#00884A',
          lime: '#8BB832',
        }
      },
      backgroundImage: {
        'bosch-supergraphic': "url('/bosch-supergraphic.png')",
        'bosch-spectrum': "linear-gradient(90deg, #A81C2B 0%, #ED0007 18%, #722055 35%, #2B3088 52%, #007BC0 70%, #00884A 86%, #8BB832 100%)",
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
      },
      boxShadow: {
        card: '0 1px 3px 0 rgba(0, 0, 0, 0.05), 0 1px 2px 0 rgba(0, 0, 0, 0.03)',
        'card-hover': '0 4px 6px -1px rgba(0, 0, 0, 0.08), 0 2px 4px -1px rgba(0, 0, 0, 0.04)',
      }
    },
  },

  plugins: [],
}

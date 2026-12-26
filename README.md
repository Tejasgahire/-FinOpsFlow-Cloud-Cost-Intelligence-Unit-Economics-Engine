# FinOpsFlow frontend

React + Vite + Recharts dashboard. Needs a current Node.js LTS release.

    npm install
    npm run dev        # open the printed URL (usually http://localhost:5173)

## Connecting the backend
Copy `.env.example` to `.env` and set `VITE_API_URL`, then restart the dev server.
The app calls `GET {VITE_API_URL}/dashboard?days=30&provider=All`.
The response must have the same shape as `getMockDashboard()` in `src/api/mockData.js`:
`providers, kpis, daily, unit, services, teams, anomalies, recommendations`.
The backend must allow requests from the frontend's origin (CORS).
`change` values are fractions (0.05 = 5%); money is in USD.

## Structure
    src/App.jsx           page layout and filters
    src/api/              data fetching and sample data
    src/components/       KPI cards, charts, tables
    src/styles.css        light and dark theme

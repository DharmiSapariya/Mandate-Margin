# Mandate Margin
A seven-screen banking security console powered by deterministic local fixtures. All payments, authority checks, risk values and policy evaluations are simulated.

## Run
With Node.js 20 or later installed, open a terminal in this folder and run `npm start`. Open http://127.0.0.1:4173 in a browser. No package installation is required. Press Ctrl+C in the terminal to stop the server.

## Project layout
- src/app.js handles screen routing and interactions.
- src/ui.js contains reusable view components and charts.
- src/provider.js supplies the mock data and policy calculations.
- src/styles.css defines the responsive layout.
- assets/ includes local fonts, icons and their licences.

Settings & health lets you exercise slow, empty, error and unavailable data states. Choose Restore fixtures to return to the default workspace.

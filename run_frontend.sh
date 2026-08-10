#!/bin/bash
# Run the F1 Telemetry frontend dev server

cd "$(dirname "$0")/frontend"

# Install dependencies if needed
if [ ! -d "node_modules" ]; then
    npm install
fi

# Run the dev server
npm run dev

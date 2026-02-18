#!/usr/bin/env bash
set -euo pipefail

echo "=== Setting up Expense Splitter ==="

echo "--- Backend ---"
cd "$(dirname "$0")/../backend"
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

echo "--- Initializing database ---"
python -c "
from app import create_app
from app.extensions import db
app = create_app()
with app.app_context():
    db.create_all()
    print('Database created.')
"

echo "--- Frontend ---"
cd ../frontend
npm install

echo "=== Setup complete ==="
echo "Start backend:  cd backend && source .venv/bin/activate && flask run --debug"
echo "Start frontend: cd frontend && npm run dev"

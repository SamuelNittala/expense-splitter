# Expense Splitter

## Project Overview
Group expense splitting app. Flask API + React frontend + SQLite.

## Architecture
- Strict client-server separation
- Backend: Python/Flask REST API at /api/*
- Frontend: React SPA (Vite)
- Communication: JSON over HTTP, JWT auth

## Key Constraints
- Money is ALWAYS integer cents (never floats)
- Splits must sum exactly to expense total
- All group-scoped routes require membership check
- Balances across a group must always net to zero (invariant)

## Commands
- Backend tests: `cd backend && source .venv/bin/activate && pytest -v`
- Frontend build: `cd frontend && npm run build`
- Frontend dev: `cd frontend && npm run dev`
- Backend dev: `cd backend && source .venv/bin/activate && flask run --debug`

## AI Rules
- Do not use floating point for money calculations
- Do not skip membership authorization checks on group routes
- Do not add features beyond what's in the design doc
- Write tests before implementation
- Keep the services layer free of Flask/HTTP concerns

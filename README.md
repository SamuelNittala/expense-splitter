# Expense Splitter

A group expense splitting application. Users create groups, log shared expenses, view who owes whom, and record payments to settle debts.

## Quick Start

### With Docker (recommended)

```bash
docker compose up
```

Open http://localhost:5173

### Manual Setup

```bash
# One-command setup
./scripts/setup.sh

# Optional: seed sample data (3 users, 1 group, 3 expenses)
./scripts/seed.sh

# Start backend (terminal 1)
cd backend && source .venv/bin/activate && flask run --debug

# Start frontend (terminal 2)
cd frontend && npm run dev
```

Open http://localhost:5173. If seeded, login with `alice@example.com` / `password123`.

## Stack

- **Backend:** Python 3.12+, Flask, SQLAlchemy, Marshmallow, PyJWT, bcrypt
- **Frontend:** React 18, TypeScript, React Query, React Router, Vite
- **Database:** SQLite

## Project Structure

```
expense-splitter/
  CLAUDE.md              # AI guidance (project-wide)
  backend/
    CLAUDE.md            # Backend AI constraints
    app/
      models/            # SQLAlchemy models (User, Group, Expense, Payment)
      schemas/           # Marshmallow validation
      routes/            # Flask blueprints (auth, groups, expenses, settlements)
      services/          # Domain logic (auth, splits, settlement)
      errors.py          # Structured error handling
    tests/               # pytest (55 tests)
  frontend/
    CLAUDE.md            # Frontend AI constraints
    src/
      api/client.ts      # Typed API client
      components/        # React components
      pages/             # Route pages
      hooks/             # Custom hooks
      utils/money.ts     # Cent formatting
  scripts/               # Setup and seed scripts
  docs/plans/            # Design doc and implementation plan
```

## Testing

```bash
cd backend && source .venv/bin/activate && pytest -v
```

55 backend tests covering:
- Unit: split algorithm (cent-accurate distribution, sum-to-total invariant)
- Unit: settlement algorithm (greedy matching, debt clearance verification)
- Integration: all API routes (auth, groups, expenses, settlements, payments)
- Validation: boundary checks, membership enforcement, error responses

## Key Technical Decisions

| Decision | Rationale |
|----------|-----------|
| Integer cents (not floats) | Prevents rounding errors in financial math |
| Services layer | Domain logic testable without HTTP |
| Greedy settlement algorithm | Simple, O(n log n), not optimal (NP-hard) but good enough |
| Marshmallow at boundaries | Validates input at API layer, not in models |
| React Query | Server state management without Redux overhead |
| SQLite | Zero-setup, file-based, sufficient for this scope |

## AI Usage

This project was built with Claude Code (Claude Opus 4.6). AI guidance files (CLAUDE.md) at three levels constrain AI behavior:

- **Root CLAUDE.md:** Project-wide rules (integer cents, membership checks, test-first)
- **Backend CLAUDE.md:** Flask patterns (app factory, service layer, schema validation)
- **Frontend CLAUDE.md:** React patterns (React Query, money formatting, query invalidation)

All AI-generated code was reviewed against the design document and verified by the test suite. The implementation plan (`docs/plans/`) was written first, reviewed, then executed task-by-task with tests before implementation.

## Known Limitations

- No refresh tokens - JWT expires after 1 hour
- SQLite single-writer - not suited for concurrent production use
- No real-time updates - manual refresh needed
- Settlement algorithm is greedy, not globally optimal
- Single currency assumed
- No soft-delete on expenses

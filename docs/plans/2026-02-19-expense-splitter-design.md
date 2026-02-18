# Expense Splitter - Design Document

Date: 2026-02-19
Status: Approved

## Overview

A group expense splitting application. Users create groups, log shared expenses, view balances, and record payments to settle debts.

**Stack:** Python/Flask (API), React (frontend), SQLite (database)
**Architecture:** Strict client-server separation. Flask API and React app are fully independent, sharing only an API contract.

## Domain Model

### Entities

**User** - id, email, password_hash, name, created_at

**Group** - id, name, created_by (FK User), created_at

**GroupMember** - id, group_id (FK Group), user_id (FK User), joined_at
- UNIQUE(group_id, user_id)

**Expense** - id, group_id (FK Group), paid_by (FK User), amount (integer, cents), description, created_at
- Constraint: paid_by must be a member of group_id
- Constraint: amount > 0

**ExpenseSplit** - id, expense_id (FK Expense), user_id (FK User), amount (integer, cents)
- Constraint: user_id must be a member of the expense's group
- Constraint: SUM(splits for an expense) == expense.amount

**Payment** - id, group_id (FK Group), paid_by (FK User), paid_to (FK User), amount (integer, cents), created_at
- Constraint: paid_by != paid_to
- Constraint: both users must be members of group_id
- Constraint: amount > 0

### Domain Rules

1. Money stored as integer cents (no floating point)
2. Only group members can create expenses or be included in splits
3. Splits must sum exactly to expense total (enforced at API level)
4. Equal split: divide evenly, distribute remainder cent-by-cent
5. Settlement algorithm: greedy matching of largest creditor with largest debtor (minimizes transactions)
6. Net balance across all group members always sums to zero (invariant)

## API Design

### Auth
- `POST /api/auth/register` - create account
- `POST /api/auth/login` - returns JWT token
- `GET /api/auth/me` - current user info

### Groups
- `POST /api/groups` - create group
- `GET /api/groups` - list user's groups
- `GET /api/groups/:id` - group detail + members
- `POST /api/groups/:id/members` - add member (by email)
- `DELETE /api/groups/:id/members/:user_id` - remove member

### Expenses
- `POST /api/groups/:id/expenses` - create expense
- `GET /api/groups/:id/expenses` - list expenses
- `DELETE /api/groups/:id/expenses/:expense_id` - delete expense

### Settlements
- `GET /api/groups/:id/balances` - current balances for all members
- `GET /api/groups/:id/settlements` - suggested settlement transactions
- `POST /api/groups/:id/payments` - record a payment

### Error Format
Consistent across all endpoints:
```json
{"error": {"code": "VALIDATION_ERROR", "message": "...", "details": [...]}}
```

### Validation
- All input validated via marshmallow schemas at the API boundary
- Authorization via JWT middleware - user must be group member for group-scoped routes

## Project Structure

```
expense-splitter/
  CLAUDE.md                    # AI guidance (project-wide)
  README.md
  docs/plans/                  # Design docs

  backend/
    pyproject.toml
    CLAUDE.md                  # Backend AI constraints
    app/
      __init__.py              # Flask app factory
      config.py                # Environment-based config
      models/                  # SQLAlchemy models (user, group, expense, payment)
      schemas/                 # Marshmallow request/response schemas
      routes/                  # Flask blueprints (auth, groups, expenses)
      services/                # Domain logic (settlement, splits)
      errors.py                # Error handling middleware
    migrations/                # Alembic migrations
    tests/
      test_models.py
      test_services.py
      test_routes.py

  frontend/
    package.json
    CLAUDE.md                  # Frontend AI constraints
    src/
      api/                     # Typed API client
      components/              # React components
      pages/                   # Page-level components
      hooks/                   # Custom hooks
    tests/

  scripts/
    setup.sh                   # One-command dev setup
    seed.sh                    # Seed sample data
```

## Auth

- JWT tokens, 1 hour expiry
- Passwords hashed with bcrypt
- Auth middleware on all /api/groups/* routes
- No refresh tokens (assessment scope)

## Testing Strategy

| Layer | What | Tool |
|-------|------|------|
| Unit | Settlement algorithm, split calculation, model constraints | pytest |
| Integration | API endpoints (auth, CRUD, validation errors) | pytest + Flask test client |
| Frontend | Component rendering, API integration | Vitest + React Testing Library |

### Priority Test Cases
1. Equal split distributes remainder cents correctly (e.g., $10 / 3 = 334, 333, 333 cents)
2. Settlement minimizes transactions (3 people -> at most 2 transactions)
3. Balances net to zero across all group members (invariant)
4. Cannot create expense for non-member
5. Splits must sum to expense total (rejects invalid input)
6. Payment recording updates balances correctly

## Observability

- Structured logging (JSON format) via Python logging
- Every API request logged: endpoint, user_id, group_id, status_code, duration_ms
- Domain events logged: expense_created, payment_recorded, settlement_calculated
- Error responses include correlation ID for tracing

## Frontend Pages

- Login / Register
- Dashboard (list of groups)
- Group detail (members, expenses, balances, settlements)
- Add expense form
- Record payment form

**State management:** React Query for server state. No Redux.

**Balance display:** "You owe X $5.00" or "X owes you $5.00"
**Settlement display:** Actionable cards with "Record Payment" button

## Key Technical Decisions

1. **Integer cents** over floats - prevents rounding errors in financial calculations
2. **Services layer** - domain logic separated from HTTP layer, testable without Flask
3. **Marshmallow schemas** - validation at the boundary, not in models
4. **App factory pattern** - configurable Flask app for testing vs production
5. **Greedy settlement** - simple, correct, O(n log n). Not optimal (that's NP-hard) but minimizes well enough
6. **SQLite** - zero setup, file-based, sufficient for assessment scope
7. **Strict client-server separation** - API contract is the interface, frontend and backend evolve independently

## Known Limitations & Risks

- No refresh tokens - users re-login after 1 hour
- SQLite doesn't handle concurrent writes well - fine for single-user assessment
- No real-time updates - polling or manual refresh needed
- Settlement algorithm is greedy, not globally optimal (but optimal is NP-hard)
- No currency support - assumes single currency
- No soft-delete on expenses - delete is permanent

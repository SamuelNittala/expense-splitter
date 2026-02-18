# Backend - Flask API

## Structure
- `app/__init__.py` - App factory (create_app)
- `app/models/` - SQLAlchemy models
- `app/schemas/` - Marshmallow validation schemas
- `app/routes/` - Flask blueprints
- `app/services/` - Pure domain logic (no Flask imports except current_app for config)
- `app/errors.py` - Error handling

## Key Rules
- Money as integer cents everywhere
- Validate at the boundary (schemas), not in models
- Services are testable without HTTP - no request/response objects
- All group routes check membership via _require_membership()
- Use AppError for business errors (returns structured JSON)

## Testing
- `pytest -v` from backend/
- conftest.py provides: app, client, db, auth_headers fixtures
- Test services independently from routes

## Dependencies
- Flask, Flask-SQLAlchemy, Flask-CORS
- Marshmallow for validation
- PyJWT + bcrypt for auth
- SQLite (file-based, no setup needed)

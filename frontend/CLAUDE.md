# Frontend - React SPA

## Structure
- `src/api/client.ts` - Typed API client (single source of truth for all API calls)
- `src/hooks/` - Custom React hooks
- `src/pages/` - Page-level route components
- `src/components/` - Reusable UI components
- `src/utils/money.ts` - Money formatting (cents to display)

## Key Rules
- Use React Query for all server state (no local state for server data)
- API client handles auth token from localStorage
- Format money using utils/money.ts (never format cents inline)
- Invalidate related queries after mutations (balances, settlements, expenses)

## Commands
- `npm run dev` - Dev server
- `npm run build` - Production build
- `npm run lint` - Lint check

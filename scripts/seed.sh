#!/usr/bin/env bash
set -euo pipefail

echo "=== Seeding sample data ==="
cd "$(dirname "$0")/../backend"
source .venv/bin/activate

python -c "
from app import create_app
from app.extensions import db
from app.services.auth import AuthService

app = create_app()
with app.app_context():
    db.create_all()

    alice = AuthService.register('alice@example.com', 'password123', 'Alice')
    bob = AuthService.register('bob@example.com', 'password123', 'Bob')
    charlie = AuthService.register('charlie@example.com', 'password123', 'Charlie')

    from app.models.group import Group, GroupMember
    group = Group(name='Weekend Trip', created_by=alice.id)
    db.session.add(group)
    db.session.flush()

    for user in [alice, bob, charlie]:
        db.session.add(GroupMember(group_id=group.id, user_id=user.id))

    from app.models.expense import Expense, ExpenseSplit
    from app.services.splits import calculate_equal_split

    expenses = [
        (alice.id, 6000, 'Hotel'),
        (bob.id, 4500, 'Dinner'),
        (charlie.id, 1500, 'Gas'),
    ]
    member_ids = [alice.id, bob.id, charlie.id]
    for paid_by, amount, desc in expenses:
        expense = Expense(group_id=group.id, paid_by=paid_by, amount=amount, description=desc)
        db.session.add(expense)
        db.session.flush()
        splits = calculate_equal_split(amount, member_ids)
        for uid, split_amount in splits.items():
            db.session.add(ExpenseSplit(expense_id=expense.id, user_id=uid, amount=split_amount))

    db.session.commit()
    print('Seeded: 3 users, 1 group, 3 expenses')
    print('Login: alice@example.com / password123')
"

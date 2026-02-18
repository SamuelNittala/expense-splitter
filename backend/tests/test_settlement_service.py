import pytest

from app.extensions import db as _db
from app.models.user import User
from app.models.group import Group, GroupMember
from app.models.expense import Expense, ExpenseSplit
from app.models.payment import Payment
from app.services.settlement import calculate_balances, calculate_settlements


@pytest.fixture
def group_with_members(app):
    """Create 3 users (Alice, Bob, Charlie) in a group directly via models."""
    alice = User(email="alice@test.com", password_hash="hashed", name="Alice")
    bob = User(email="bob@test.com", password_hash="hashed", name="Bob")
    charlie = User(email="charlie@test.com", password_hash="hashed", name="Charlie")
    _db.session.add_all([alice, bob, charlie])
    _db.session.flush()

    group = Group(name="Test Group", created_by=alice.id)
    _db.session.add(group)
    _db.session.flush()

    for user in [alice, bob, charlie]:
        _db.session.add(GroupMember(group_id=group.id, user_id=user.id))
    _db.session.commit()

    return {
        "group": group,
        "alice": alice,
        "bob": bob,
        "charlie": charlie,
    }


class TestCalculateBalances:
    def test_no_expenses_all_balances_zero(self, group_with_members):
        data = group_with_members
        balances = calculate_balances(data["group"].id)

        assert balances[data["alice"].id] == 0
        assert balances[data["bob"].id] == 0
        assert balances[data["charlie"].id] == 0

    def test_single_expense_split_equally(self, group_with_members):
        """Alice pays $30, split 3 ways: Alice +2000, Bob -1000, Charlie -1000."""
        data = group_with_members
        group = data["group"]
        alice, bob, charlie = data["alice"], data["bob"], data["charlie"]

        expense = Expense(
            group_id=group.id, paid_by=alice.id, amount=3000, description="Dinner"
        )
        _db.session.add(expense)
        _db.session.flush()

        _db.session.add(ExpenseSplit(expense_id=expense.id, user_id=alice.id, amount=1000))
        _db.session.add(ExpenseSplit(expense_id=expense.id, user_id=bob.id, amount=1000))
        _db.session.add(ExpenseSplit(expense_id=expense.id, user_id=charlie.id, amount=1000))
        _db.session.commit()

        balances = calculate_balances(group.id)

        assert balances[alice.id] == 2000
        assert balances[bob.id] == -1000
        assert balances[charlie.id] == -1000

    def test_balances_sum_to_zero(self, group_with_members):
        """Invariant: net balances always sum to zero, even with multiple expenses."""
        data = group_with_members
        group = data["group"]
        alice, bob, charlie = data["alice"], data["bob"], data["charlie"]

        # Alice pays $30
        e1 = Expense(group_id=group.id, paid_by=alice.id, amount=3000, description="Dinner")
        _db.session.add(e1)
        _db.session.flush()
        _db.session.add(ExpenseSplit(expense_id=e1.id, user_id=alice.id, amount=1000))
        _db.session.add(ExpenseSplit(expense_id=e1.id, user_id=bob.id, amount=1000))
        _db.session.add(ExpenseSplit(expense_id=e1.id, user_id=charlie.id, amount=1000))

        # Bob pays $15
        e2 = Expense(group_id=group.id, paid_by=bob.id, amount=1500, description="Taxi")
        _db.session.add(e2)
        _db.session.flush()
        _db.session.add(ExpenseSplit(expense_id=e2.id, user_id=alice.id, amount=500))
        _db.session.add(ExpenseSplit(expense_id=e2.id, user_id=bob.id, amount=500))
        _db.session.add(ExpenseSplit(expense_id=e2.id, user_id=charlie.id, amount=500))

        _db.session.commit()

        balances = calculate_balances(group.id)
        assert sum(balances.values()) == 0

    def test_multiple_expenses_exact_values(self, group_with_members):
        """Alice pays $30, Bob pays $15 - verify exact balances."""
        data = group_with_members
        group = data["group"]
        alice, bob, charlie = data["alice"], data["bob"], data["charlie"]

        e1 = Expense(group_id=group.id, paid_by=alice.id, amount=3000, description="Dinner")
        _db.session.add(e1)
        _db.session.flush()
        _db.session.add(ExpenseSplit(expense_id=e1.id, user_id=alice.id, amount=1000))
        _db.session.add(ExpenseSplit(expense_id=e1.id, user_id=bob.id, amount=1000))
        _db.session.add(ExpenseSplit(expense_id=e1.id, user_id=charlie.id, amount=1000))

        e2 = Expense(group_id=group.id, paid_by=bob.id, amount=1500, description="Taxi")
        _db.session.add(e2)
        _db.session.flush()
        _db.session.add(ExpenseSplit(expense_id=e2.id, user_id=alice.id, amount=500))
        _db.session.add(ExpenseSplit(expense_id=e2.id, user_id=bob.id, amount=500))
        _db.session.add(ExpenseSplit(expense_id=e2.id, user_id=charlie.id, amount=500))

        _db.session.commit()

        balances = calculate_balances(group.id)

        # Alice: paid 3000, owes 1500 -> +1500
        # Bob: paid 1500, owes 1500 -> 0
        # Charlie: paid 0, owes 1500 -> -1500
        assert balances[alice.id] == 1500
        assert balances[bob.id] == 0
        assert balances[charlie.id] == -1500

    def test_balances_account_for_payments(self, group_with_members):
        """Payments should adjust balances: sent increases, received decreases."""
        data = group_with_members
        group = data["group"]
        alice, bob, charlie = data["alice"], data["bob"], data["charlie"]

        expense = Expense(
            group_id=group.id, paid_by=alice.id, amount=3000, description="Dinner"
        )
        _db.session.add(expense)
        _db.session.flush()
        _db.session.add(ExpenseSplit(expense_id=expense.id, user_id=alice.id, amount=1000))
        _db.session.add(ExpenseSplit(expense_id=expense.id, user_id=bob.id, amount=1000))
        _db.session.add(ExpenseSplit(expense_id=expense.id, user_id=charlie.id, amount=1000))

        # Bob pays Alice $10 (1000 cents)
        payment = Payment(group_id=group.id, paid_by=bob.id, paid_to=alice.id, amount=1000)
        _db.session.add(payment)
        _db.session.commit()

        balances = calculate_balances(group.id)

        # Alice: paid 3000, owes 1000, received 1000 -> 3000 - 1000 - 1000 = +1000
        # Bob: paid 0, owes 1000, sent 1000 -> 0 - 1000 + 1000 = 0
        # Charlie: paid 0, owes 1000 -> -1000
        assert balances[alice.id] == 1000
        assert balances[bob.id] == 0
        assert balances[charlie.id] == -1000


class TestCalculateSettlements:
    def test_no_balances_empty_settlements(self, group_with_members):
        data = group_with_members
        settlements = calculate_settlements(data["group"].id)
        assert settlements == []

    def test_simple_settlement(self, group_with_members):
        """Alice pays $30 split 3 ways -> Bob->Alice 1000, Charlie->Alice 1000."""
        data = group_with_members
        group = data["group"]
        alice, bob, charlie = data["alice"], data["bob"], data["charlie"]

        expense = Expense(
            group_id=group.id, paid_by=alice.id, amount=3000, description="Dinner"
        )
        _db.session.add(expense)
        _db.session.flush()
        _db.session.add(ExpenseSplit(expense_id=expense.id, user_id=alice.id, amount=1000))
        _db.session.add(ExpenseSplit(expense_id=expense.id, user_id=bob.id, amount=1000))
        _db.session.add(ExpenseSplit(expense_id=expense.id, user_id=charlie.id, amount=1000))
        _db.session.commit()

        settlements = calculate_settlements(group.id)

        assert len(settlements) == 2
        # Both should pay Alice
        for s in settlements:
            assert s["to"] == alice.id
            assert s["amount"] == 1000
        from_ids = {s["from"] for s in settlements}
        assert from_ids == {bob.id, charlie.id}

    def test_settlements_clear_all_debts(self, group_with_members):
        """Applying settlements should zero out all balances."""
        data = group_with_members
        group = data["group"]
        alice, bob, charlie = data["alice"], data["bob"], data["charlie"]

        e1 = Expense(group_id=group.id, paid_by=alice.id, amount=3000, description="Dinner")
        _db.session.add(e1)
        _db.session.flush()
        _db.session.add(ExpenseSplit(expense_id=e1.id, user_id=alice.id, amount=1000))
        _db.session.add(ExpenseSplit(expense_id=e1.id, user_id=bob.id, amount=1000))
        _db.session.add(ExpenseSplit(expense_id=e1.id, user_id=charlie.id, amount=1000))

        e2 = Expense(group_id=group.id, paid_by=bob.id, amount=1500, description="Taxi")
        _db.session.add(e2)
        _db.session.flush()
        _db.session.add(ExpenseSplit(expense_id=e2.id, user_id=alice.id, amount=500))
        _db.session.add(ExpenseSplit(expense_id=e2.id, user_id=bob.id, amount=500))
        _db.session.add(ExpenseSplit(expense_id=e2.id, user_id=charlie.id, amount=500))
        _db.session.commit()

        balances = calculate_balances(group.id)
        settlements = calculate_settlements(group.id)

        # Apply settlements to balances
        for s in settlements:
            balances[s["from"]] += s["amount"]
            balances[s["to"]] -= s["amount"]

        for balance in balances.values():
            assert balance == 0

    def test_at_most_n_minus_1_transactions(self, group_with_members):
        """Settlement should need at most n-1 transactions for n people."""
        data = group_with_members
        group = data["group"]
        alice, bob, charlie = data["alice"], data["bob"], data["charlie"]

        e1 = Expense(group_id=group.id, paid_by=alice.id, amount=3000, description="Dinner")
        _db.session.add(e1)
        _db.session.flush()
        _db.session.add(ExpenseSplit(expense_id=e1.id, user_id=alice.id, amount=1000))
        _db.session.add(ExpenseSplit(expense_id=e1.id, user_id=bob.id, amount=1000))
        _db.session.add(ExpenseSplit(expense_id=e1.id, user_id=charlie.id, amount=1000))
        _db.session.commit()

        settlements = calculate_settlements(group.id)
        num_members = 3
        assert len(settlements) <= num_members - 1

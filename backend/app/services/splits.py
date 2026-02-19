from app.errors import AppError


class SplitError(AppError):
    pass


def calculate_equal_split(total_cents: int, member_ids: list[int]) -> dict[int, int]:
    """Split total_cents equally among members. Remainder distributed one cent at a time.

    Args:
        total_cents: Total amount in cents (must be positive)
        member_ids: List of user IDs to split among (must be non-empty)

    Returns:
        Dict mapping user_id to their share in cents. Sum always equals total_cents.

    Raises:
        SplitError: If total_cents <= 0 or member_ids is empty
    """
    if total_cents <= 0:
        raise SplitError("INVALID_AMOUNT", "Amount must be positive")
    if not member_ids:
        raise SplitError("NO_MEMBERS", "At least one member required")

    num_members = len(member_ids)
    base_share = total_cents // num_members
    remainder = total_cents % num_members

    shares = {}
    for i, member_id in enumerate(member_ids):
        shares[member_id] = base_share + (1 if i < remainder else 0)

    return shares

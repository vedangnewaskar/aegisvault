
from decimal import Decimal, InvalidOperation
from uuid import uuid4

from sqlalchemy import select

from app.models import Account, SavingsGoal


class SavingsGoalRepository:
    VALID_STATUSES = {"active", "completed", "paused"}

    def __init__(self, database_manager):
        self.database_manager = database_manager

    @staticmethod
    def _money(value):
        try:
            amount = Decimal(str(value))
        except (InvalidOperation, TypeError, ValueError):
            raise ValueError("Amount must be a valid decimal.")

        if not amount.is_finite():
            raise ValueError("Amount must be finite.")

        if amount.as_tuple().exponent < -4:
            raise ValueError("Amount cannot exceed 4 decimal places.")

        return amount

    @staticmethod
    def _currency(value):
        if (
            not isinstance(value, str)
            or len(value) != 3
            or not value.isalpha()
        ):
            raise ValueError("Currency must be a 3-letter code.")
        return value.upper()

    def create(
        self,
        name,
        target_amount,
        description=None,
        current_amount=Decimal("0"),
        currency_code="INR",
        linked_account_id=None,
        target_date=None,
    ):
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Goal name cannot be empty.")

        name = name.strip()
        if len(name) > 100:
            raise ValueError("Goal name cannot exceed 100 characters.")

        if description is not None and (
            not isinstance(description, str) or len(description) > 500
        ):
            raise ValueError("Description must be at most 500 characters.")

        target = self._money(target_amount)
        current = self._money(current_amount)

        if target <= 0:
            raise ValueError("Target amount must be positive.")

        if current < 0 or current > target:
            raise ValueError("Current amount must be between zero and target.")

        currency_code = self._currency(currency_code)

        with self.database_manager.session() as session:
            if linked_account_id is not None:
                account = session.get(Account, linked_account_id)
                if account is None or not account.is_active:
                    raise ValueError("Linked account must be active.")

            goal = SavingsGoal(
                id=str(uuid4()),
                name=name,
                description=description,
                target_amount=target,
                current_amount=current,
                currency_code=currency_code,
                linked_account_id=linked_account_id,
                target_date=target_date,
                status="completed" if current == target else "active",
            )

            session.add(goal)
            session.commit()
            return goal

    def get_by_id(self, goal_id):
        with self.database_manager.session() as session:
            return session.get(SavingsGoal, goal_id)

    def list_goals(self, status=None):
        if status is not None and status not in self.VALID_STATUSES:
            raise ValueError("Invalid savings goal status.")

        with self.database_manager.session() as session:
            statement = select(SavingsGoal)

            if status is not None:
                statement = statement.where(SavingsGoal.status == status)

            return list(
                session.scalars(
                    statement.order_by(SavingsGoal.created_at.desc())
                ).all()
            )

    def update(self, goal_id, **updates):
        allowed = {
            "name", "description", "target_amount", "currency_code",
            "linked_account_id", "target_date", "status",
        }

        invalid = set(updates) - allowed
        if invalid:
            raise ValueError(f"Unsupported fields: {sorted(invalid)}")

        if not updates:
            raise ValueError("At least one update is required.")

        if "name" in updates:
            if not isinstance(updates["name"], str) or not updates["name"].strip():
                raise ValueError("Goal name cannot be empty.")
            updates["name"] = updates["name"].strip()
            if len(updates["name"]) > 100:
                raise ValueError("Goal name cannot exceed 100 characters.")

        if "target_amount" in updates:
            updates["target_amount"] = self._money(updates["target_amount"])
            if updates["target_amount"] <= 0:
                raise ValueError("Target must be positive.")

        if "currency_code" in updates:
            updates["currency_code"] = self._currency(updates["currency_code"])

        if "status" in updates and updates["status"] not in self.VALID_STATUSES:
            raise ValueError("Invalid savings goal status.")

        with self.database_manager.session() as session:
            goal = session.get(SavingsGoal, goal_id)
            if goal is None:
                raise ValueError("Savings goal not found.")

            if "linked_account_id" in updates:
                account_id = updates["linked_account_id"]
                if account_id is not None:
                    account = session.get(Account, account_id)
                    if account is None or not account.is_active:
                        raise ValueError("Linked account must be active.")

            new_target = updates.get("target_amount", goal.target_amount)
            if goal.current_amount > new_target:
                raise ValueError("Target cannot be lower than current savings.")

            for field, value in updates.items():
                setattr(goal, field, value)

            if goal.current_amount == goal.target_amount:
                goal.status = "completed"
            elif goal.status == "completed":
                goal.status = "active"

            session.commit()
            return goal

    def add_contribution(self, goal_id, amount):
        amount = self._money(amount)
        if amount <= 0:
            raise ValueError("Contribution must be positive.")

        with self.database_manager.session() as session:
            goal = session.get(SavingsGoal, goal_id)

            if goal is None:
                raise ValueError("Savings goal not found.")

            if goal.status != "active":
                raise ValueError("Only active goals accept contributions.")

            new_amount = goal.current_amount + amount
            if new_amount > goal.target_amount:
                raise ValueError("Contribution would exceed the goal target.")

            goal.current_amount = new_amount

            if new_amount == goal.target_amount:
                goal.status = "completed"

            session.commit()
            return goal

    def withdraw(self, goal_id, amount):
        amount = self._money(amount)
        if amount <= 0:
            raise ValueError("Withdrawal must be positive.")

        with self.database_manager.session() as session:
            goal = session.get(SavingsGoal, goal_id)

            if goal is None:
                raise ValueError("Savings goal not found.")

            if goal.status == "paused":
                raise ValueError("Cannot withdraw from a paused goal.")

            if amount > goal.current_amount:
                raise ValueError("Withdrawal exceeds current savings.")

            goal.current_amount -= amount

            if goal.status == "completed":
                goal.status = "active"

            session.commit()
            return goal

    def set_status(self, goal_id, status):
        if status not in self.VALID_STATUSES:
            raise ValueError("Invalid savings goal status.")

        with self.database_manager.session() as session:
            goal = session.get(SavingsGoal, goal_id)
            if goal is None:
                raise ValueError("Savings goal not found.")

            if status == "completed" and goal.current_amount != goal.target_amount:
                raise ValueError("A goal can only be completed when fully funded.")

            goal.status = status
            session.commit()
            return goal

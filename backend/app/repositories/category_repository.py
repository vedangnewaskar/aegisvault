
from uuid import uuid4

from sqlalchemy import select

from app.models import Category


class CategoryRepository:
    """Database operations for income and expense categories."""

    VALID_TYPES = {"income", "expense"}

    def __init__(self, database_manager):
        self.database_manager = database_manager

    @staticmethod
    def _validate_name(name: str) -> str:
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Category name cannot be empty.")
        name = name.strip()
        if len(name) > 100:
            raise ValueError("Category name cannot exceed 100 characters.")
        return name

    @classmethod
    def _validate_type(cls, category_type: str) -> None:
        if category_type not in cls.VALID_TYPES:
            raise ValueError("Category type must be income or expense.")

    @staticmethod
    def _validate_description(description):
        if description is not None and not isinstance(description, str):
            raise ValueError("Description must be a string or None.")
        if description is not None and len(description) > 500:
            raise ValueError("Description cannot exceed 500 characters.")

    def _validate_parent(
        self,
        session,
        category_type: str,
        parent_id: str | None,
        category_id: str | None = None,
    ) -> None:
        if parent_id is None:
            return

        visited = set()
        current_id = parent_id

        while current_id is not None:
            if current_id == category_id:
                raise ValueError("A category cannot be its own ancestor.")

            if current_id in visited:
                raise ValueError("Category hierarchy contains a cycle.")

            visited.add(current_id)
            parent = session.get(Category, current_id)

            if parent is None:
                raise ValueError("Parent category does not exist.")

            if parent.category_type != category_type:
                raise ValueError(
                    "Parent category must have the same category type."
                )

            if not parent.is_active:
                raise ValueError("Parent category must be active.")

            current_id = parent.parent_id

    def create(
        self,
        name: str,
        category_type: str,
        description: str | None = None,
        parent_id: str | None = None,
    ) -> Category:
        name = self._validate_name(name)
        self._validate_type(category_type)
        self._validate_description(description)

        with self.database_manager.session() as session:
            self._validate_parent(session, category_type, parent_id)

            existing = session.scalar(
                select(Category).where(
                    Category.name == name,
                    Category.category_type == category_type,
                )
            )
            if existing is not None:
                raise ValueError(
                    "A category with this name and type already exists."
                )

            category = Category(
                id=str(uuid4()),
                name=name,
                category_type=category_type,
                description=description,
                parent_id=parent_id,
                is_active=True,
            )

            session.add(category)
            session.commit()
            return category

    def get_by_id(self, category_id: str) -> Category | None:
        with self.database_manager.session() as session:
            return session.get(Category, category_id)

    def list_categories(
        self,
        category_type: str | None = None,
        active_only: bool = True,
    ) -> list[Category]:
        if category_type is not None:
            self._validate_type(category_type)

        with self.database_manager.session() as session:
            statement = select(Category)

            if category_type is not None:
                statement = statement.where(
                    Category.category_type == category_type
                )

            if active_only:
                statement = statement.where(Category.is_active.is_(True))

            statement = statement.order_by(
                Category.category_type,
                Category.name,
            )

            return list(session.scalars(statement).all())

    def update(self, category_id: str, **updates) -> Category:
        allowed_fields = {"name", "description", "parent_id", "is_active"}
        invalid_fields = set(updates) - allowed_fields

        if invalid_fields:
            raise ValueError(
                f"Unsupported category fields: {sorted(invalid_fields)}"
            )

        if not updates:
            raise ValueError("At least one update field is required.")

        if "name" in updates:
            updates["name"] = self._validate_name(updates["name"])

        if "description" in updates:
            self._validate_description(updates["description"])

        if "is_active" in updates and not isinstance(
            updates["is_active"], bool
        ):
            raise ValueError("is_active must be a boolean.")

        with self.database_manager.session() as session:
            category = session.get(Category, category_id)

            if category is None:
                raise ValueError("Category not found.")

            new_parent_id = updates.get("parent_id", category.parent_id)
            self._validate_parent(
                session,
                category.category_type,
                new_parent_id,
                category_id=category.id,
            )

            new_name = updates.get("name", category.name)
            duplicate = session.scalar(
                select(Category).where(
                    Category.name == new_name,
                    Category.category_type == category.category_type,
                    Category.id != category.id,
                )
            )
            if duplicate is not None:
                raise ValueError(
                    "A category with this name and type already exists."
                )

            for field, value in updates.items():
                setattr(category, field, value)

            session.commit()
            return category

    def deactivate(self, category_id: str) -> Category:
        return self.update(category_id, is_active=False)

    def activate(self, category_id: str) -> Category:
        return self.update(category_id, is_active=True)

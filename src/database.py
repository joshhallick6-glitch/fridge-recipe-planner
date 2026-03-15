import json
import sqlite3
from datetime import datetime


class FridgeDatabase:
    def __init__(self, db_path: str = "fridge.db"):
        self.db_path = db_path
        self._init_db()

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _init_db(self):
        conn = self._get_conn()
        try:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS ingredients (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    quantity REAL DEFAULT 1,
                    unit TEXT DEFAULT '',
                    category TEXT DEFAULT 'other',
                    source TEXT DEFAULT 'manual' CHECK(source IN ('vision', 'manual')),
                    date_added TEXT NOT NULL,
                    date_expires TEXT,
                    is_active INTEGER DEFAULT 1
                );

                CREATE TABLE IF NOT EXISTS recipes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    description TEXT DEFAULT '',
                    ingredients_json TEXT NOT NULL,
                    instructions TEXT NOT NULL,
                    servings INTEGER DEFAULT 4,
                    prep_time INTEGER DEFAULT 0,
                    cook_time INTEGER DEFAULT 0,
                    generated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS meal_plan (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    recipe_id INTEGER NOT NULL,
                    planned_date TEXT NOT NULL,
                    meal_slot TEXT DEFAULT 'dinner'
                        CHECK(meal_slot IN ('breakfast', 'lunch', 'dinner', 'snack')),
                    status TEXT DEFAULT 'planned'
                        CHECK(status IN ('planned', 'cooked', 'cancelled')),
                    FOREIGN KEY (recipe_id) REFERENCES recipes(id)
                );

                CREATE TABLE IF NOT EXISTS photo_uploads (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    filename TEXT NOT NULL,
                    ingredients_found TEXT DEFAULT '[]',
                    uploaded_at TEXT NOT NULL
                );
            """)
            conn.commit()
        finally:
            conn.close()

    # --- Ingredients ---

    def add_ingredient(
        self,
        name: str,
        quantity: float = 1,
        unit: str = "",
        category: str = "other",
        source: str = "manual",
        date_expires: str | None = None,
    ) -> int:
        conn = self._get_conn()
        try:
            cursor = conn.execute(
                """INSERT INTO ingredients
                   (name, quantity, unit, category, source, date_added, date_expires)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (name, quantity, unit, category, source, datetime.now().isoformat(), date_expires),
            )
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()

    def get_ingredients(self, active_only: bool = True) -> list[dict]:
        conn = self._get_conn()
        try:
            query = "SELECT * FROM ingredients"
            if active_only:
                query += " WHERE is_active = 1"
            query += " ORDER BY category, name"
            rows = conn.execute(query).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def get_ingredient(self, ingredient_id: int) -> dict | None:
        conn = self._get_conn()
        try:
            row = conn.execute(
                "SELECT * FROM ingredients WHERE id = ?", (ingredient_id,)
            ).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def update_ingredient(self, ingredient_id: int, **kwargs) -> bool:
        allowed = {"name", "quantity", "unit", "category", "date_expires", "is_active"}
        updates = {k: v for k, v in kwargs.items() if k in allowed}
        if not updates:
            return False
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = [*list(updates.values()), ingredient_id]
        conn = self._get_conn()
        try:
            cursor = conn.execute(
                f"UPDATE ingredients SET {set_clause} WHERE id = ?",
                values,
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    def delete_ingredient(self, ingredient_id: int) -> bool:
        return self.update_ingredient(ingredient_id, is_active=0)

    def add_ingredients_bulk(self, ingredients: list[dict], source: str = "vision") -> list[int]:
        ids = []
        for ing in ingredients:
            row_id = self.add_ingredient(
                name=ing["name"],
                quantity=ing.get("quantity", 1),
                unit=ing.get("unit", ""),
                category=ing.get("category", "other"),
                source=source,
            )
            ids.append(row_id)
        return ids

    # --- Recipes ---

    def add_recipe(
        self,
        name: str,
        description: str,
        ingredients_json: list[dict],
        instructions: str,
        servings: int = 4,
        prep_time: int = 0,
        cook_time: int = 0,
    ) -> int:
        conn = self._get_conn()
        try:
            cursor = conn.execute(
                """INSERT INTO recipes
                   (name, description, ingredients_json, instructions, servings,
                    prep_time, cook_time, generated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    name,
                    description,
                    json.dumps(ingredients_json),
                    instructions,
                    servings,
                    prep_time,
                    cook_time,
                    datetime.now().isoformat(),
                ),
            )
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()

    def get_recipes(self) -> list[dict]:
        conn = self._get_conn()
        try:
            rows = conn.execute("SELECT * FROM recipes ORDER BY generated_at DESC").fetchall()
            recipes = []
            for r in rows:
                recipe = dict(r)
                recipe["ingredients_json"] = json.loads(recipe["ingredients_json"])
                recipes.append(recipe)
            return recipes
        finally:
            conn.close()

    def get_recipe(self, recipe_id: int) -> dict | None:
        conn = self._get_conn()
        try:
            row = conn.execute("SELECT * FROM recipes WHERE id = ?", (recipe_id,)).fetchone()
            if row:
                recipe = dict(row)
                recipe["ingredients_json"] = json.loads(recipe["ingredients_json"])
                return recipe
            return None
        finally:
            conn.close()

    # --- Meal Plan ---

    def add_to_meal_plan(
        self,
        recipe_id: int,
        planned_date: str,
        meal_slot: str = "dinner",
    ) -> int:
        conn = self._get_conn()
        try:
            cursor = conn.execute(
                """INSERT INTO meal_plan (recipe_id, planned_date, meal_slot)
                   VALUES (?, ?, ?)""",
                (recipe_id, planned_date, meal_slot),
            )
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()

    def get_meal_plan(
        self, start_date: str | None = None, end_date: str | None = None
    ) -> list[dict]:
        conn = self._get_conn()
        try:
            query = """
                SELECT mp.*, r.name as recipe_name, r.description as recipe_description
                FROM meal_plan mp
                JOIN recipes r ON mp.recipe_id = r.id
            """
            params = []
            if start_date and end_date:
                query += " WHERE mp.planned_date BETWEEN ? AND ?"
                params = [start_date, end_date]
            query += " ORDER BY mp.planned_date, mp.meal_slot"
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def update_meal_plan_status(self, plan_id: int, status: str) -> bool:
        conn = self._get_conn()
        try:
            cursor = conn.execute(
                "UPDATE meal_plan SET status = ? WHERE id = ?",
                (status, plan_id),
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    # --- Photo Uploads ---

    def add_photo_upload(self, filename: str, ingredients_found: list[str]) -> int:
        conn = self._get_conn()
        try:
            cursor = conn.execute(
                """INSERT INTO photo_uploads (filename, ingredients_found, uploaded_at)
                   VALUES (?, ?, ?)""",
                (filename, json.dumps(ingredients_found), datetime.now().isoformat()),
            )
            conn.commit()
            return cursor.lastrowid
        finally:
            conn.close()

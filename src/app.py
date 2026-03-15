import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask


def create_app():
    load_dotenv()
    root_dir = Path(__file__).parent.parent
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder=str(root_dir / "static"),
    )
    app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-secret-key")

    # Ensure uploads directory exists
    uploads_dir = str(root_dir / "uploads")
    os.makedirs(uploads_dir, exist_ok=True)
    app.config["UPLOAD_FOLDER"] = uploads_dir

    # Initialize database
    from database import FridgeDatabase

    app.config["db"] = FridgeDatabase()

    # Register blueprints
    from routes.ingredients import ingredients_bp
    from routes.meal_plan import meal_plan_bp
    from routes.recipes import recipes_bp
    from routes.vision import vision_bp

    app.register_blueprint(ingredients_bp)
    app.register_blueprint(vision_bp)
    app.register_blueprint(recipes_bp)
    app.register_blueprint(meal_plan_bp)

    # Index route
    @app.route("/")
    def index():
        from flask import render_template

        db = app.config["db"]
        return render_template(
            "index.html",
            ingredient_count=len(db.get_ingredients()),
            recipe_count=len(db.get_recipes()),
        )

    return app

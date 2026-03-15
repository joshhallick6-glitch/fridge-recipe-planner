import os

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from services.recipe_service import RecipeService

recipes_bp = Blueprint("recipes", __name__)


def _get_recipe_service() -> RecipeService:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    return RecipeService(api_key=api_key)


@recipes_bp.route("/recipes")
def recipes():
    db = current_app.config["db"]
    all_recipes = db.get_recipes()
    ingredient_count = len(db.get_ingredients())
    return render_template("recipes.html", recipes=all_recipes, ingredient_count=ingredient_count)


@recipes_bp.route("/recipes/generate", methods=["POST"])
def generate_recipes():
    db = current_app.config["db"]
    ingredients = db.get_ingredients()

    if not ingredients:
        flash("Add some ingredients first before generating recipes.", "error")
        return redirect(url_for("recipes.recipes"))

    num_recipes = int(request.form.get("num_recipes", 7))
    service = _get_recipe_service()

    try:
        generated = service.generate_weekly_recipes(ingredients, num_recipes=num_recipes)
    except Exception as e:
        flash(f"Error generating recipes: {e}", "error")
        return redirect(url_for("recipes.recipes"))

    if not generated:
        flash("Could not generate recipes. Please try again.", "error")
        return redirect(url_for("recipes.recipes"))

    # Save all generated recipes to database
    for recipe in generated:
        db.add_recipe(
            name=recipe["name"],
            description=recipe.get("description", ""),
            ingredients_json=recipe.get("ingredients", []),
            instructions=recipe.get("instructions", ""),
            servings=recipe.get("servings", 4),
            prep_time=recipe.get("prep_time", 0),
            cook_time=recipe.get("cook_time", 0),
        )

    flash(f"Generated {len(generated)} new recipes!", "success")
    return redirect(url_for("recipes.recipes"))


@recipes_bp.route("/recipes/<int:recipe_id>")
def recipe_detail(recipe_id):
    db = current_app.config["db"]
    recipe = db.get_recipe(recipe_id)
    if not recipe:
        flash("Recipe not found.", "error")
        return redirect(url_for("recipes.recipes"))
    return render_template("recipe_detail.html", recipe=recipe)

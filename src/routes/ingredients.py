from flask import (
    Blueprint,
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)

from services.ingredient_service import IngredientService

ingredients_bp = Blueprint("ingredients", __name__)


def _get_service() -> IngredientService:
    return IngredientService(current_app.config["db"])


@ingredients_bp.route("/ingredients", methods=["GET", "POST"])
def ingredients():
    service = _get_service()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if not name:
            flash("Ingredient name is required.", "error")
            return redirect(url_for("ingredients.ingredients"))
        service.add(
            name=name,
            quantity=float(request.form.get("quantity", 1)),
            unit=request.form.get("unit", ""),
            category=request.form.get("category", "other"),
            date_expires=request.form.get("date_expires") or None,
        )
        flash(f"Added {name}.", "success")
        return redirect(url_for("ingredients.ingredients"))

    grouped = service.get_grouped_by_category()
    all_ingredients = service.get_all_active()
    return render_template("ingredients.html", grouped=grouped, ingredients=all_ingredients)


@ingredients_bp.route("/ingredients/<int:ingredient_id>/edit", methods=["POST"])
def edit_ingredient(ingredient_id):
    service = _get_service()
    name = request.form.get("name", "").strip()
    if not name:
        flash("Ingredient name is required.", "error")
        return redirect(url_for("ingredients.ingredients"))
    service.update(
        ingredient_id,
        name=name,
        quantity=float(request.form.get("quantity", 1)),
        unit=request.form.get("unit", ""),
        category=request.form.get("category", "other"),
        date_expires=request.form.get("date_expires") or None,
    )
    flash(f"Updated {name}.", "success")
    return redirect(url_for("ingredients.ingredients"))


@ingredients_bp.route("/ingredients/<int:ingredient_id>/delete", methods=["POST"])
def delete_ingredient(ingredient_id):
    service = _get_service()
    service.delete(ingredient_id)
    flash("Ingredient removed.", "success")
    return redirect(url_for("ingredients.ingredients"))


@ingredients_bp.route("/api/ingredients")
def api_ingredients():
    service = _get_service()
    return jsonify(service.get_all_active())

from datetime import datetime, timedelta

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for

meal_plan_bp = Blueprint("meal_plan", __name__)


@meal_plan_bp.route("/meal-plan")
def meal_plan():
    db = current_app.config["db"]

    # Default to current week (Monday to Sunday)
    today = datetime.now().date()
    start = today - timedelta(days=today.weekday())  # Monday
    end = start + timedelta(days=6)  # Sunday

    week_offset = request.args.get("week", 0, type=int)
    start += timedelta(weeks=week_offset)
    end += timedelta(weeks=week_offset)

    plans = db.get_meal_plan(start.isoformat(), end.isoformat())
    recipes = db.get_recipes()

    # Build calendar grid
    days = []
    for i in range(7):
        day = start + timedelta(days=i)
        day_plans = [p for p in plans if p["planned_date"] == day.isoformat()]
        days.append({"date": day, "plans": day_plans})

    return render_template(
        "meal_plan.html",
        days=days,
        recipes=recipes,
        week_offset=week_offset,
        start_date=start,
        end_date=end,
    )


@meal_plan_bp.route("/meal-plan/add", methods=["POST"])
def add_to_plan():
    db = current_app.config["db"]
    recipe_id = request.form.get("recipe_id", type=int)
    planned_date = request.form.get("planned_date", "")
    meal_slot = request.form.get("meal_slot", "dinner")

    if not recipe_id:
        flash("Please select a recipe.", "error")
        return redirect(url_for("meal_plan.meal_plan"))

    if not planned_date:
        # Default to today
        planned_date = datetime.now().date().isoformat()

    db.add_to_meal_plan(recipe_id, planned_date, meal_slot)
    flash("Added to meal plan!", "success")

    # Redirect back to referrer if from recipe detail, else meal plan
    referrer = request.referrer
    if referrer and "/recipes/" in referrer:
        return redirect(referrer)
    return redirect(url_for("meal_plan.meal_plan"))


@meal_plan_bp.route("/meal-plan/<int:plan_id>/update", methods=["POST"])
def update_plan(plan_id):
    db = current_app.config["db"]
    status = request.form.get("status", "planned")
    db.update_meal_plan_status(plan_id, status)
    flash(f"Meal marked as {status}.", "success")
    return redirect(url_for("meal_plan.meal_plan"))

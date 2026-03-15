import os
import uuid

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from services.vision_service import VisionService

vision_bp = Blueprint("vision", __name__)


def _get_vision_service() -> VisionService:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    return VisionService(api_key=api_key)


@vision_bp.route("/upload", methods=["GET", "POST"])
def upload():
    if request.method == "POST":
        if "photo" not in request.files:
            flash("No file selected.", "error")
            return redirect(url_for("vision.upload"))

        file = request.files["photo"]
        if file.filename == "":
            flash("No file selected.", "error")
            return redirect(url_for("vision.upload"))

        service = _get_vision_service()
        if not service.allowed_file(file.filename):
            flash("Invalid file type. Use PNG, JPG, WEBP, or GIF.", "error")
            return redirect(url_for("vision.upload"))

        # Save with unique filename
        ext = file.filename.rsplit(".", 1)[1].lower()
        filename = f"{uuid.uuid4().hex}.{ext}"
        filepath = os.path.join(current_app.config["UPLOAD_FOLDER"], filename)
        file.save(filepath)

        # Identify ingredients via Claude Vision
        try:
            ingredients = service.identify_ingredients(filepath)
        except Exception as e:
            flash(f"Error analyzing image: {e}", "error")
            return redirect(url_for("vision.upload"))

        # Store in session for confirmation
        session["pending_ingredients"] = ingredients
        session["upload_filename"] = filename

        # Log the upload
        db = current_app.config["db"]
        db.add_photo_upload(filename, [i["name"] for i in ingredients])

        return render_template("upload_confirm.html", ingredients=ingredients, filename=filename)

    return render_template("upload.html")


@vision_bp.route("/upload/confirm", methods=["POST"])
def confirm_upload():
    ingredients = session.pop("pending_ingredients", [])
    session.pop("upload_filename", "")

    if not ingredients:
        flash("No ingredients to confirm.", "error")
        return redirect(url_for("vision.upload"))

    # Filter to only selected ingredients
    selected_indices = request.form.getlist("selected")
    confirmed = []
    for idx in selected_indices:
        try:
            i = int(idx)
            if 0 <= i < len(ingredients):
                ing = ingredients[i]
                # Allow user overrides from the form
                ing["name"] = request.form.get(f"name_{i}", ing["name"])
                qty = request.form.get(f"quantity_{i}")
                if qty:
                    ing["quantity"] = float(qty)
                unit = request.form.get(f"unit_{i}")
                if unit is not None:
                    ing["unit"] = unit
                cat = request.form.get(f"category_{i}")
                if cat:
                    ing["category"] = cat
                confirmed.append(ing)
        except (ValueError, IndexError):
            continue

    if confirmed:
        db = current_app.config["db"]
        db.add_ingredients_bulk(confirmed, source="vision")
        flash(f"Added {len(confirmed)} ingredients from photo.", "success")
    else:
        flash("No ingredients selected.", "error")

    return redirect(url_for("ingredients.ingredients"))

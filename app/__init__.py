from flask import Flask, jsonify, request, render_template, redirect, url_for

from . import db


def create_app(config=None):
    app = Flask(__name__)
    app.config["DB_PATH"] = "todo.db"

    if config:
        app.config.update(config)

    db.init_db(app.config["DB_PATH"])
    register_routes(app)
    return app


def register_routes(app):
    # ---------- UI (server-rendered HTML) ----------

    @app.get("/")
    def index():
        tasks = db.list_tasks(app.config["DB_PATH"])
        return render_template("index.html", tasks=tasks)

    @app.post("/tasks")
    def create_task_ui():
        title = request.form.get("title", "").strip()
        if title:
            db.create_task(app.config["DB_PATH"], title)
        return redirect(url_for("index"))

    @app.post("/tasks/<int:task_id>/toggle")
    def toggle_task_ui(task_id):
        db.toggle_task(app.config["DB_PATH"], task_id)
        return redirect(url_for("index"))

    @app.post("/tasks/<int:task_id>/delete")
    def delete_task_ui(task_id):
        db.delete_task(app.config["DB_PATH"], task_id)
        return redirect(url_for("index"))

    # ---------- JSON API ----------

    @app.get("/api/tasks")
    def list_tasks_api():
        return jsonify(db.list_tasks(app.config["DB_PATH"])), 200

    @app.post("/api/tasks")
    def create_task_api():
        data = request.get_json(silent=True) or {}
        title = (data.get("title") or "").strip()
        if not title:
            return jsonify({"error": "Поле 'title' обязательно"}), 400
        task = db.create_task(app.config["DB_PATH"], title)
        return jsonify(task), 201

    @app.delete("/api/tasks/<int:task_id>")
    def delete_task_api(task_id):
        db.delete_task(app.config["DB_PATH"], task_id)
        return jsonify({"result": "deleted"}), 200

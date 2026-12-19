# VERSION : 2.0 - Le Grand Amélioration (Agenda + Notes avec Date, Heure et Recherche)
# Bienvenue dans la version 2.0 ! On ajoute des super-pouvoirs à notre application.

from flask import Flask, request, jsonify
import sqlite3
import json
import datetime
import os
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

# --- ÉTAPE 2 : CONFIGURATION ---

# Récupération du dossier contenant backend.py
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Emplacement de config.json
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")

# Lecture de la configuration

try:
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        config = json.load(f)

    # Récupération des chemins depuis config.json
    DB_PATH = os.path.join(BASE_DIR, config["db_path"])
    LOG_PATH = os.path.join(BASE_DIR, config["log_path"])

except (FileNotFoundError, json.JSONDecodeError, KeyError) as e:
    raise RuntimeError(
        f"Erreur de configuration : {e}"
    ) from e

# --- ÉTAPE 3 : LE SYSTÈME DE LOG (DEBUG) ---
def log_error(message):
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{now}] | ERROR | {message}\n"
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(log_entry)
    except:
        pass
    print(f"Une erreur a été notée dans le journal : {message}")

# --- ÉTAPE 4 : CONNEXION À LA BASE DE DONNÉES ---
def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    return conn, cur

# --- ÉTAPE 5.1 : route Surveillance du serveur et de la base de données ---
# -- Cette route permet de vérifier si le serveur et la base de données sont opérationnels. --

@app.route('/api/health', methods=['GET'])
def health():
    try:
        # Vérification de la connexion SQLite
        conn = sqlite3.connect(DB_PATH)
        conn.execute("SELECT 1")
        conn.close()

        return jsonify({
            "status": "running",
            "service": "MonAgendaBlocNote",
            "database": "connected"
        }), 200

    except Exception as e:
        log_error(f"Health check : {e}")

        return jsonify({
            "status": "error",
            "database": "disconnected"
        }), 503

# --- ÉTAPE 5.2 : LES ROUTES (Les "portes" de notre application) ---

@app.route('/get_tasks', methods=['GET'])
def get_tasks():
    try:
        conn, cur = get_db_connection()
        cur.execute("SELECT id, content, date, time FROM tasks")
        rows = cur.fetchall()
        tasks = [{"id": row[0], "content": row[1], "date": row[2], "time": row[3]} for row in rows]
        conn.close()
        return jsonify({"tasks": tasks})
    except Exception as e:
        log_error(str(e))
        return jsonify({"error": "Impossible de lire les tâches"}), 500

@app.route('/add_task', methods=['POST'])
def add_task():
    try:
        data = request.get_json()
        content = data.get('content')
        date = data.get('date')
        time = data.get('time')
        if content:
            conn, cur = get_db_connection()
            cur.execute("INSERT INTO tasks (content, date, time) VALUES (?, ?, ?)", (content, date, time))
            conn.commit()
            conn.close()
            return jsonify({"message": "Tâche ajoutée !"}), 200
        return jsonify({"error": "Le contenu est vide"}), 400
    except Exception as e:
        log_error(str(e))
        return jsonify({"error": "Impossible d'ajouter la tâche"}), 500

@app.route('/delete_task', methods=['POST'])
def delete_task():
    try:
        data = request.get_json()
        task_id = data.get('id')
        if task_id:
            conn, cur = get_db_connection()
            cur.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            conn.commit()
            conn.close()
            return jsonify({"message": "Tâche supprimée !"}), 200
        return jsonify({"error": "ID manquant"}), 400
    except Exception as e:
        log_error(str(e))
        return jsonify({"error": "Impossible de supprimer la tâche"}), 500

@app.route('/search_tasks', methods=['GET'])
def search_tasks():
    try:
        query = request.args.get('q', '').lower()
        conn, cur = get_db_connection()
        cur.execute("SELECT id, content, date, time FROM tasks WHERE content LIKE ?", (f'%{query}%',))
        rows = cur.fetchall()
        tasks = [{"id": row[0], "content": row[1], "date": row[2], "time": row[3]} for row in rows]
        conn.close()
        return jsonify({"tasks": tasks})
    except Exception as e:
        log_error(str(e))
        return jsonify({"error": "Erreur de recherche"}), 500

@app.route('/get_notes', methods=['GET'])
def get_notes():
    try:
        conn, cur = get_db_connection()
        cur.execute("SELECT id, theme, content FROM notes")
        rows = cur.fetchall()
        notes = [{"id": row[0], "theme": row[1], "content": row[2]} for row in rows]
        conn.close()
        return jsonify({"notes": notes})
    except Exception as e:
        log_error(str(e))
        return jsonify({"error": "Impossible de lire les notes"}), 500

@app.route('/add_note', methods=['POST'])
def add_note():
    try:
        data = request.get_json()
        content = data.get('content')
        theme = data.get('theme')
        if content and theme:
            conn, cur = get_db_connection()
            cur.execute("INSERT INTO notes (theme, content) VALUES (?, ?)", (theme, content))
            conn.commit()
            conn.close()
            return jsonify({"message": "Note enregistrée !"}), 200
        return jsonify({"error": "Contenu ou thème manquant"}), 400
    except Exception as e:
        log_error(str(e))
        return jsonify({"error": "Impossible d'ajouter la note"}), 500

@app.route('/delete_note', methods=['POST'])
def delete_note():
    try:
        data = request.get_json()
        note_id = data.get('id')
        if note_id:
            conn, cur = get_db_connection()
            cur.execute("DELETE FROM notes WHERE id = ?", (note_id,))
            conn.commit()
            conn.close()
            return jsonify({"message": "Note supprimée !"}), 200
        return jsonify({"error": "ID manquant"}), 400
    except Exception as e:
        log_error(str(e))
        return jsonify({"error": "Impossible de supprimer la note"}), 500

@app.route('/search_notes', methods=['GET'])
def search_notes():
    try:
        query = request.args.get('q', '').lower()
        conn, cur = get_db_connection()
        cur.execute("SELECT id, theme, content FROM notes WHERE content LIKE ?", (f'%{query}%',))
        rows = cur.fetchall()
        notes = [{"id": row[0], "theme": row[1], "content": row[2]} for row in rows]
        conn.close()
        return jsonify({"notes": notes})
    except Exception as e:
        log_error(str(e))
        return jsonify({"error": "Erreur de recherche"}), 500

# --- ÉTAPE 6 : LANCEMENT DE L'APPLICATION ---
# -- Limite le serveur à l'adresse localhost pour des raisons de sécurité --
if __name__ == '__main__':
    app.run(
        host='127.0.0.1',
        port=5000,
        debug=False,
        use_reloader=False
    )
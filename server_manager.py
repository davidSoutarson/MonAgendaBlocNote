
import os
import sys
import json
import time
import subprocess
import urllib.request
import secrets


from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


# ==========================================
# 1. CONFIGURATION
# ==========================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

BACKEND_PATH = os.path.join(BASE_DIR, "backend.py")

MANAGER_HOST = "127.0.0.1"
MANAGER_PORT = 5001

BACKEND_HOST = "127.0.0.1"
BACKEND_PORT = 5000

LOG_PATH = os.path.join(BASE_DIR, "server_output.log")

# Chemin du fichier contenant le token de gestion
TOKEN_PATH = os.path.join(BASE_DIR, "manager_token.js")
# Génération d'un token sécurisé pour le gestionnaire
MANAGER_TOKEN = secrets.token_urlsafe(32)

backend_process = None

#==========================================
# 1.1 Création du fichier manager_token.js si nécessaire
#==========================================

def create_token_file():
    with open(TOKEN_PATH, "w", encoding="utf-8") as file:
        file.write(f'const MANAGER_TOKEN = "{MANAGER_TOKEN}";\n')

create_token_file()

# ==========================================
# 2. VERIFICATION DU BACKEND
# ==========================================

def check_backend():

    try:
        url = f"http://{BACKEND_HOST}:{BACKEND_PORT}/api/health"

        with urllib.request.urlopen(url, timeout=2) as response:
            data = json.loads(response.read().decode("utf-8"))

            return (
                response.status == 200
                and data.get("status") == "running"
                and data.get("database") == "connected"
            )

    except Exception:
        return False


# ==========================================
# 3. ETAT DU SERVEUR
# ==========================================

def get_server_status():

    global backend_process

    if backend_process is not None:

        if backend_process.poll() is not None:
            backend_process = None

    if check_backend():

        return {
            "status": "running",
            "managed": backend_process is not None
        }

    return {
        "status": "stopped",
        "managed": False
    }


# ==========================================
# 4. DEMARRAGE DU BACKEND
# ==========================================

def start_server():

    global backend_process

    if backend_process is not None:

        if backend_process.poll() is None:
            return {"message": "Serveur déjà géré"}, 200

        backend_process = None

    if check_backend():
        return {"error": "Le port 5000 est déjà utilisé"}, 409

    try:

        log_file = open(LOG_PATH, "a", encoding="utf-8")

        backend_process = subprocess.Popen(
            [sys.executable, BACKEND_PATH],
            cwd=BASE_DIR,
            stdin=subprocess.DEVNULL,
            stdout=log_file,
            stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
        )

        log_file.close()

        # Attendre que Flask démarre
        for _ in range(20):

            if backend_process.poll() is not None:
                backend_process = None
                return {"error": "Le backend a échoué au démarrage"}, 500

            if check_backend():
                return {"message": "Serveur démarré"}, 200

            time.sleep(0.5)

        return {"error": "Délai de démarrage dépassé"}, 504

    except Exception as e:

        backend_process = None

        return {"error": str(e)}, 500


# ==========================================
# 5. ARRET DU BACKEND
# ==========================================

def stop_server():

    global backend_process

    if backend_process is None:
        return {"error": "Aucun processus géré"}, 409

    if backend_process.poll() is not None:
        backend_process = None
        return {"message": "Serveur déjà arrêté"}, 200

    try:

        backend_process.terminate()

        try:
            backend_process.wait(timeout=5)

        except subprocess.TimeoutExpired:
            backend_process.kill()
            backend_process.wait(timeout=5)

        backend_process = None

        return {"message": "Serveur arrêté"}, 200

    except Exception as e:

        return {"error": str(e)}, 500


# ==========================================
# 6. API DU GESTIONNAIRE
# ==========================================

class ManagerHandler(BaseHTTPRequestHandler):

    def send_json(self, data, status=200):

        response = json.dumps(data).encode("utf-8")

        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "null")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(response)))
        self.end_headers()

        self.wfile.write(response)

    def check_origin(self):

        origin = self.headers.get("Origin")

        # Vérifier l'origine de la requête
        if origin is not None and origin != "null":
            return False

        # Vérifier le jeton de sécurité
        token = self.headers.get("X-Manager-Token")

        return token == MANAGER_TOKEN

#==========================================
# 7. GESTION DES REQUÊTES HTTP
#==========================================

    # autorise la vérification préalable du navigateur.
    def do_OPTIONS(self):

        origin = self.headers.get("Origin")

        if origin != "null":
            self.send_response(403)
            self.end_headers()
            return

        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "null")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "X-Manager-Token")
        self.send_header("Access-Control-Max-Age", "600")
        self.end_headers()

    # protege la consulation du stutus du serveur
    def do_GET(self):

        if not self.check_origin():
            self.send_json({"error": "Origine refusée"}, 403)
            return

        if self.path == "/status":
            self.send_json(get_server_status())

        else:
            self.send_json({"error": "Route inconnue"}, 404)

    # protege le demarrage et l'arret du serveur
    def do_POST(self):

        if not self.check_origin():
            self.send_json({"error": "Origine refusée"}, 403)
            return

        if self.path == "/start":
            data, status = start_server()
            self.send_json(data, status)

        elif self.path == "/stop":
            data, status = stop_server()
            self.send_json(data, status)

        else:
            self.send_json({"error": "Route inconnue"}, 404)

    def log_message(self, format, *args):
        print(f"[Gestionnaire] {format % args}")


# ==========================================
# 8. DEMARRAGE DU GESTIONNAIRE
# ==========================================

if __name__ == "__main__":

    try:

        server = ThreadingHTTPServer(
            (MANAGER_HOST, MANAGER_PORT),
            ManagerHandler
        )

        print("----------------------------------")
        print(" MonAgendaBlocNote - Gestionnaire")
        print("----------------------------------")
        print(f"Gestionnaire : http://{MANAGER_HOST}:{MANAGER_PORT}")
        print("En attente des commandes...")
        print("CTRL + C pour arrêter")

        server.serve_forever()

    except KeyboardInterrupt:
        print("\nArrêt du gestionnaire.")

        if backend_process is not None:
            stop_server()

    except OSError as e:
        print(f"Impossible de démarrer le gestionnaire : {e}")

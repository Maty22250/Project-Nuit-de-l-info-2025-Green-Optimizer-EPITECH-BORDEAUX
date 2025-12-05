# analyzer.py

import requests
from bs4 import BeautifulSoup
import os
import json
from datetime import datetime
import time
import subprocess
import glob

REPORT_DIR = "reports"
os.makedirs(REPORT_DIR, exist_ok=True)

# --- 1. CHARGEMENT DES CHEMINS DEPUIS config.json ---
CONFIG_PATH = "config.json"
try:
    with open(CONFIG_PATH, 'r') as f:
        config = json.load(f)
        NODE_PATH = config.get("NODE_PATH")
        LIGHTHOUSE_JS_PATH = config.get("LIGHTHOUSE_JS_PATH")
except Exception:
    NODE_PATH = ""
    LIGHTHOUSE_JS_PATH = ""


def get_file_size(url):
    """Récupère la taille d'un fichier via une requête HEAD."""
    try:
        response = requests.head(url, timeout=5, allow_redirects=True)
        response.raise_for_status()
        return int(response.headers.get('content-length', 0))
    except Exception:
        return 0


def run_lighthouse_audit(url):
    """Exécute Lighthouse en utilisant les chemins absolus."""
    temp_report_path = os.path.join(REPORT_DIR, "temp_lighthouse_report.json")
    lighthouse_score = 0

    if not NODE_PATH or not LIGHTHOUSE_JS_PATH:
        print("Erreur: Chemins Node/Lighthouse manquants dans config.json. Score 0.")
        return 0.0

    CHROME_FLAGS = "--headless --no-sandbox --disable-gpu --disable-dev-shm-usage"

    command = [
        NODE_PATH,
        LIGHTHOUSE_JS_PATH,
        url,
        f"--output=json",
        f"--output-path={temp_report_path}",
        "--quiet",
        "--only-categories=performance",
        f"--chrome-flags={CHROME_FLAGS}",
        "--max-wait-for-load=120000",
        "--preset=desktop"
    ]

    try:
        print(f"-> Exécution de Lighthouse (Mode Stable).")
        subprocess.run(command, check=True, capture_output=True, text=True, timeout=120)

        time.sleep(1)
        with open(temp_report_path, 'r', encoding='utf-8') as f:
            report = json.load(f)
            score = report['categories']['performance']['score'] * 100
            lighthouse_score = round(score, 1)

    except subprocess.CalledProcessError as e:
        print(f"Erreur d'exécution de Lighthouse (subprocess): {e.stderr}")
        return 0.0
    except subprocess.TimeoutExpired:
        print(f"Erreur lors de la lecture du rapport Lighthouse: Command timed out after 120 seconds")
        return 0.0
    except Exception as e:
        print(f"Erreur lors de la lecture du rapport Lighthouse: {e}")
        return 0.0

    finally:
        if os.path.exists(temp_report_path):
            try:
                os.remove(temp_report_path)
            except Exception:
                pass

    return lighthouse_score


def analyze_page(url="https://montemboeuf.fr/"):
    """Analyse complète du site web : taille, requêtes et score Lighthouse."""

    # --- NETTOYAGE DE L'URL ---
    url = url.replace('https://https://', 'https://')
    url = url.replace('http://http://', 'http://')

    if not url.startswith(('http://', 'https://')):
        url = 'https://' + url
    # --- FIN DU NETTOYAGE ---

    print(f"-> Démarrage de l'analyse pour {url}")

    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, 'html.parser')

        total_size = len(response.content)
        resources = []

        selectors = {
            'css': ('link', 'href', 'rel', ['stylesheet']),
            'js': ('script', 'src', None, None),
            'img': ('img', 'src', None, None),
        }

        for res_type, (tag, attr_url, attr_filter, filter_values) in selectors.items():
            elements = soup.find_all(tag)

            for el in elements:
                if attr_filter and el.get(attr_filter) not in filter_values:
                    continue

                resource_url = el.get(attr_url)

                if not resource_url or resource_url.startswith(('mailto:', '#', 'data:')):
                    continue

                if not resource_url.startswith(('http://', 'https://')):
                    resource_url = requests.compat.urljoin(url, resource_url)

                size = get_file_size(resource_url)
                total_size += size

                resources.append({
                    'type': res_type,
                    'url': resource_url,
                    'size': size,
                })

        total_requests = len(resources) + 1  # +1 pour le document HTML principal

    except requests.exceptions.RequestException as e:
        print(f"Erreur de requête HTTP: {e}")
        return None
    except Exception as e:
        print(f"Erreur lors du parsing: {e}")
        return None

    # Lancement de Lighthouse
    lighthouse_score = run_lighthouse_audit(url)

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

    analysis_report = {
        'timestamp': datetime.now().isoformat(),
        'url': url,
        'total_size_kb': round(total_size / 1024, 2),
        'total_requests': total_requests,
        'lighthouse_score': lighthouse_score,
        'resources': resources,
    }

    # Sauvegarde du rapport
    report_filename = f"{timestamp}_report.json"
    report_path = os.path.join(REPORT_DIR, report_filename)

    with open(report_path, 'w', encoding='utf-8') as f:
        json.dump(analysis_report, f, indent=4)

    print(f"-> Analyse terminée. Rapport sauvegardé dans {report_path}")
    print(
        f"-> Taille totale: {analysis_report['total_size_kb']} KB | Requêtes: {total_requests} | Score Lighthouse: {lighthouse_score}")

    return analysis_report


if __name__ == '__main__':
    # Exemple d'utilisation
    # analyze_page("https://www.nuitdelinfo.com/")
    pass
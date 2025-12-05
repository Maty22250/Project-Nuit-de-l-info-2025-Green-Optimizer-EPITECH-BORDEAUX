# app.py

from flask import Flask, render_template, request, jsonify
import os
import json
import glob
from analyzer import analyze_page
from optimizer import automatic_optimization
from datetime import datetime

app = Flask(__name__)
REPORT_DIR = "reports"
os.makedirs(REPORT_DIR, exist_ok=True)


def load_reports():
    """
    Charge tous les rapports JSON valides, les trie par nom de fichier (le plus récent en premier).
    """
    reports = []

    # Tri par nom de fichier (contient le timestamp)
    report_files = sorted(glob.glob(os.path.join(REPORT_DIR, "*.json")), reverse=True)

    for filepath in report_files:
        filename = os.path.basename(filepath)

        if 'temp_lighthouse_report' in filename:
            continue

        if not (filename.startswith('20') or filename.startswith('OPTIMIZED_')):
            continue

        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                report = json.load(f)

                if report.get('lighthouse_score', 0) > 0.1:
                    reports.append(report)

        except Exception:
            continue

    return reports


@app.route('/')
def dashboard():
    reports = load_reports()
    # latest_report est le RAPPORT LE PLUS RÉCENT (peut être OPTIMIZED_)
    latest_report = reports[0] if reports else None

    return render_template('dashboard.html', reports=reports, latest_report=latest_report)


@app.route('/api/analyze', methods=['GET'])
def run_analysis_route():
    url = request.args.get('url', 'https://www.nuitdelinfo.com/')
    report_data = analyze_page(url)

    if report_data and report_data.get('lighthouse_score', 0) > 0.1:
        return jsonify({
            "status": "success",
            "message": "Analyse terminée.",
            "report": report_data
        })
    else:
        return jsonify({"status": "error",
                        "message": "Échec de l'analyse ou score Lighthouse (0) non valide. Vérifiez config.json."}), 500


@app.route('/api/optimize')
def run_optimization():
    """Route pour lancer la simulation d'optimisation et générer le diff."""

    report_before, report_after = automatic_optimization()

    if report_after:
        return jsonify({
            "status": "success",
            "message": "Optimisation terminée.",
            "before": report_before,
            "after": report_after
        })
    else:
        return jsonify({"status": "error", "message": "Échec de l'optimisation ou aucun rapport valide trouvé."}), 500


if __name__ == '__main__':
    default_url = 'https://www.nuitdelinfo.com/'

    print(f"URL d'analyse par défaut : {default_url}")
    print("Assurez-vous que Node.js et Lighthouse CLI sont installés globalement (npm install -g lighthouse).")

    app.run(debug=True)
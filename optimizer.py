# optimizer.py

import os
import json
from datetime import datetime
import glob
import time

OPTIMIZED_DIR = "reports"


def get_latest_report(report_dir="reports"):
    """
    Récupère le dernier rapport JSON valide généré, en utilisant la date de modification
    du fichier (mtime) pour garantir le rapport le plus récent.
    """

    report_files_paths = glob.glob(os.path.join(report_dir, "*.json"))

    # Tri par date de modification (le plus récent en premier)
    report_files_sorted = sorted(
        report_files_paths,
        key=os.path.getmtime,
        reverse=True
    )

    for filepath in report_files_sorted:
        filename = os.path.basename(filepath)

        if 'temp_lighthouse_report' in filename:
            continue

        if not (filename.startswith('20') or filename.startswith('OPTIMIZED_')):
            continue

        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                report = json.load(f)

                if report.get('lighthouse_score', 0) > 0.1:
                    return report, filename
        except Exception:
            continue

    return None, None


def automatic_optimization():
    """
    Simule l'optimisation (Front-end + Serveur/Recherche) et génère un rapport 'après'.
    """

    report_before, filename_before = get_latest_report()

    if not report_before:
        print("Erreur: Aucun rapport d'analyse 'avant' valide trouvé pour commencer l'optimisation.")
        return None, None

    print(f"\n[1/3] Démarrage de l'optimisation simulée basée sur l'analyse: {filename_before}")

    score_before = report_before.get('lighthouse_score', 50)

    # --- RÈGLES DE GAIN DÉTERMINISTES (Anciennes règles fixes) ---
    if score_before < 40:
        simulated_reduction = 0.30
        score_gain = 30.0
    elif score_before < 70:
        simulated_reduction = 0.15
        score_gain = 25.0
    else:
        simulated_reduction = 0.05
        score_gain = 10.0

    if score_before > 80:
        score_gain = max(5.0, score_gain * 0.5)

    print(f"[2/3] Optimisation appliquée (Simulée): {simulated_reduction:.0%} de réduction de taille (Front-end).")
    print(f"[3/3] Gain de score Lighthouse: +{round(score_gain, 1)} points.")

    # --- Génération du Rapport 'Après Optimisation' ---

    report_after = report_before.copy()
    report_after['timestamp'] = datetime.now().isoformat()
    report_after[
        'optimizations'] = f"Compression Gzip/Brotli, Minification CSS/JS, Optimisation Serveur (Gain simulé: {round(score_gain, 1)} pts)"

    # Application du gain de poids
    new_size_kb = report_before['total_size_kb'] * (1 - simulated_reduction)
    report_after['total_size_kb'] = round(new_size_kb, 2)

    # Application du gain de score total
    new_score = report_before['lighthouse_score'] + score_gain
    report_after['lighthouse_score'] = round(min(100.0, new_score), 1)

    time.sleep(0.5)

    # Sauvegarde le rapport "après"
    filename_after = f"OPTIMIZED_{datetime.now().strftime('%Y%m%d_%H%M%S')}_report.json"
    filepath_after = os.path.join(OPTIMIZED_DIR, filename_after)

    with open(filepath_after, 'w', encoding='utf-8') as f:
        json.dump(report_after, f, indent=4)

    return report_before, report_after
import pandas as pd
import re
import warnings
import autogen
import warnings
from agents import text_agents, caldera_agents, code_agents
from agents.text_agents import task_coordinator_agent, internet_agent
from utils.shared_config import clean_working_directory
import time


#FONCTIONS DE CALCUL DES MÉTRIQUES 

def calculate_metrics(y_true: set, y_pred: set):
    tp = len(y_true.intersection(y_pred))
    fp = len(y_pred - y_true)
    fn = len(y_true - y_pred)
    
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0
    
    def f_beta(p, r, beta):
        return (1 + beta**2) * (p * r) / ((beta**2 * p) + r) if (p + r) > 0 else 0

    return {
        "precision": precision,
        "recall": recall,
        "f1": f_beta(precision, recall, 1),
        "f2": f_beta(precision, recall, 2)
    }

#FONCTION D'EXTRACTION RÉELLE (VIA AGENTS) 

def run_agent_extraction(url):
    # 1. Initialisation et nettoyage
    warnings.filterwarnings("ignore", category=UserWarning)
    clean_working_directory("/caldera")
    clean_working_directory("/pdf")
    clean_working_directory("/code")

    # 2. Enregistrement des outils
    text_agents.register_tools()
    caldera_agents.register_tools()
    code_agents.register_tools()

    # 3. Définition de la tâche - SILENT mis à True
    scenario_tasks = [
        {
            "recipient": internet_agent,
            "message": f"Download the HTML report at {url}",
            "summary_method": "last_msg",
            "carryover": "Extract all MITRE ATT&CK technique IDs (Txxxx).",
            "clear_history": True,
            "silent": True, # <--- ICI : Désactive l'affichage de la conversation
        }
    ]

    # 4. Exécution silencieuse
    print(f"Analyse en cours : {url} ...", end="\r")
    
    chat_results = task_coordinator_agent.initiate_chats(scenario_tasks)

    # 5. Extraction des résultats
    final_output = chat_results[0].summary
    
    # Extraction regex
    raw_techniques = re.findall(r"T\d{4}(?:\.\d{3})?", final_output)
    # Nettoyage : "T1059.001" -> "T1059"
    techniques = {t.split('.')[0] for t in raw_techniques}
    return set(techniques)


#PROCESSUS D'ÉVALUATION COMPLET 
def evaluate_system(csv_path):
    # Chargement du dataset
    df = pd.read_csv(csv_path)
    
    all_metrics = []
    all_durations = []  # <--- Liste pour stocker les temps par URL
    
    print(f"\n🚀 Démarrage de l'évaluation sur {len(df)} rapports...\n")

    for index, row in df.iterrows():
        url = row['url']
        # Vérité terrain
        true_techs = set(re.findall(r"T\d{4}(?:\.\d{3})?", str(row['ground_truth'])))
        
        print(f"\n--- ANALYSE {index + 1}/{len(df)} : {url} ---")
        
        try:
            start_time = time.perf_counter()  # <--- Démarrage du chronomètre
            
            # Extraction par les agents
            predicted_techs = run_agent_extraction(url)
            
            end_time = time.perf_counter()  # <--- Fin du chronomètre
            duration = end_time - start_time
            all_durations.append(duration)  # <--- On stocke le temps
            
            # Calcul des scores
            metrics = calculate_metrics(true_techs, predicted_techs)
            all_metrics.append(metrics)
            
            print(f"\n Terminé pour cette URL")
            print(f"   Trouvé: {predicted_techs}")
            print(f"   Attendu: {true_techs}")
            print(f"   F1-Score local: {metrics['f1']:.2f}")
            print(f"    Temps de traitement : {duration:.2f} secondes")

        except Exception as e:
            print(f" Erreur sur l'URL {url} : {e}")

    # --- SYNTHÈSE FINALE ---
    if all_metrics:
        df_results = pd.DataFrame(all_metrics)
        print("\n" + "="*50)
        print(" RÉSULTATS GLOBAUX DE L'ÉVALUATION")
        print("="*50)
        print(df_results.mean())
        if all_durations:
            avg_duration = sum(all_durations) / len(all_durations)
            print(f" Temps moyen de traitement par rapport : {avg_duration:.2f} secondes")
        print("="*50)
    else:
        print("Aucune donnée d'évaluation collectée.")

# EXÉCUTION 

if __name__ == "__main__":
    # Assure-toi que 'dataset_evaluation.csv' existe dans le dossier
    evaluate_system('dataset_evaluation.csv')
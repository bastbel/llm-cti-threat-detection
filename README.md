# llm-cti-threat-detection
# LLM CTI Threat Detection

Ce projet est une extension expérimentale des agents LLM pour la cybersécurité, permettant l’automatisation de la détection, l’analyse et la classification des menaces. Il s’inspire du dépôt [NVISO Cyber Security LLM Agents](https://github.com/NVISOsecurity/cyber-security-llm-agents) et inclut des modifications pour faciliter son utilisation, notamment la création du fichier `Application.py` comme point d’entrée.

---

## Prérequis

Avant de commencer, assurez-vous d’avoir installé les éléments suivants :

1. **CALDERA**  
   Ce projet s’appuie sur CALDERA pour l’exécution et la simulation de scénarios de cyber-menaces.  
   - Installer CALDERA : [https://github.com/mitre/caldera](https://github.com/mitre/caldera)  
   - Configurer vos accès dans le fichier `.env` du dépôt :
     ```env
     CALDERA_URL=http://localhost:8888
     CALDERA_USER=admin
     CALDERA_PASS=your_password
     ```

2. **Python 3.11.3**  
   Assurez-vous que Python 3.11.3 est installé sur votre machine.

3. **Créer un environnement virtuel** (recommandé) :
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux / macOS
   venv\Scripts\activate     # Windows
   ```

---

## Installation des dépendances

Installez toutes les dépendances nécessaires via `requirements.txt` :

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

---

## Lancement de l’application

Pour faciliter l’utilisation, un fichier `Application.py` a été créé.  
Il permet de lancer tous les agents LLM et le pipeline d’analyse de menaces automatiquement.

```bash
python Application.py
```

Fonctionnalités incluses :  
- Initialisation des agents LLM pour CTI  
- Traitement des données et logs  
- Détection et classification des menaces  
- Évaluation des résultats sur des datasets de test  

---

## Structure du projet

- `agents/` : Contient les scripts pour chaque agent LLM  
- `notebooks/` : Notebooks pour expérimenter avec les modèles et prompts  
- `tools/` et `utils/` : Scripts utilitaires pour le traitement des données  
- `Application.py` : Point d’entrée pour lancer l’application complète  
- `dataset.csv` et `dataset_evaluation.csv` : Jeux de données pour tests et évaluations  
- `.env_template` : Exemple de configuration pour les accès CALDERA  

---

## Personnalisation

- Modifiez le fichier `.env` avec vos informations CALDERA  
- Vous pouvez ajouter vos propres datasets dans le dossier `datasets/`  
- Les notebooks sont disponibles pour expérimenter ou ajuster les prompts LLM  

---

## Références et crédits

Ce projet s’inspire de :  
- [NVISO Cyber Security LLM Agents](https://github.com/NVISOsecurity/cyber-security-llm-agents)  
  Merci aux auteurs pour leur travail et leur inspiration  

---

## Notes

- Ce projet est expérimental et destiné à la recherche  
- Il n’est pas recommandé de l’utiliser en production sans adaptations et tests supplémentaires  
- Assurez-vous que CALDERA est fonctionnel avant de lancer l’application

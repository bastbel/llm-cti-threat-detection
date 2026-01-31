import pandas as pd

def preprocess_mitre_dataset(file_path, output_path=None):
    try:
        # 1. Chargement du dataset
        df = pd.read_csv(file_path)
        
        # 2. Sélection des colonnes pertinentes
        columns_to_keep = ['url', 'ground_truth']
        
        if not set(columns_to_keep).issubset(df.columns):
            missing = list(set(columns_to_keep) - set(df.columns))
            print(f"Erreur : Les colonnes suivantes sont manquantes : {missing}")
            return None

        df_cleaned = df[columns_to_keep].copy()

        # 3. Nettoyage pour supprimer les lignes où l'URL ou le ground truth serait vide
        df_cleaned.dropna(subset=['url', 'ground_truth'], inplace=True)
        
        # Nettoyer les espaces blancs éventuels autour des IDs dans ground_truth
        df_cleaned['ground_truth'] = df_cleaned['ground_truth'].str.strip()

        print(f"Prétraitement terminé. Nombre d'entrées : {len(df_cleaned)}")
        
        # 4. Sauvegarde optionnelle
        if output_path:
            df_cleaned.to_csv(output_path, index=False)
            print(f"Fichier sauvegardé sous : {output_path}")
            
        return df_cleaned

    except Exception as e:
        print(f"Une erreur est survenue : {e}")
        return None

# Utilisation
dataset_final = preprocess_mitre_dataset('dataset.csv', 'dataset_evaluation.csv')

print(dataset_final.head())
# caldera_gui.py
import sys
import os
import json
import sqlite3
from datetime import datetime
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QAction, QMessageBox, QVBoxLayout,
    QHBoxLayout, QListWidget, QPushButton, QTextEdit, QLabel, QSplitter,
    QLineEdit, QComboBox, QTableWidget, QTableWidgetItem, QListWidgetItem
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal

# --- import code existant ---
import actions.agent_actions as agent_actions
import run_agents

# --- Worker thread pour exécuter run_scenario ---
class ScenarioWorker(QThread):
    progress = pyqtSignal(str)
    finished_signal = pyqtSignal(str)
    error_signal = pyqtSignal(str)

    def __init__(self, scenario_name):
        super().__init__()
        self.scenario_name = scenario_name

    def run(self):
        try:
            class EmittingStream:
                def __init__(self, signal):
                    self.signal = signal

                def write(self, text):
                    if text.strip():
                        self.signal.emit(text)

                def flush(self):
                    pass

            old_stdout = sys.stdout
            old_stderr = sys.stderr
            sys.stdout = EmittingStream(self.progress)
            sys.stderr = EmittingStream(self.progress)

            try:
                print(f"[{datetime.now().isoformat()}] Démarrage du scénario {self.scenario_name}...")

                # --- Injection temporaire des scénarios utilisateur ---
                import actions.agent_actions as agent_actions
                if hasattr(self, 'user_scenarios'):
                    for name, seq in self.user_scenarios.items():
                        agent_actions.scenarios[name] = seq

                # --- Injection temporaire des actions utilisateur ---
                if hasattr(self, 'user_actions'):
                    for name, act in self.user_actions.items():
                        agent_actions.actions[name] = act


                run_agents.run_scenario(self.scenario_name)

            finally:
                sys.stdout = old_stdout
                sys.stderr = old_stderr

            self.finished_signal.emit(f"[{datetime.now().isoformat()}] Scénario terminé.\n")

        except Exception:
            import traceback
            tb = traceback.format_exc()
            self.error_signal.emit(tb)


# --- UI principale ---
class MainWindow(QMainWindow):
    BASE_SCEN_FILE = "actions/base_scenarios.json"
    BASE_ACT_FILE = "actions/base_actions.json"
    USER_SCEN_FILE = "actions/user_scenarios.json"
    USER_ACT_FILE = "actions/user_actions.json"

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Caldera Controller — GUI")
        self.resize(1200, 800)
        self.worker = None

        # stylesheet sombre et simple
        self.setStyleSheet("""
            QWidget { background: #121212; color: #e0e0e0; font-family: Inter, Arial, sans-serif; }
            QListWidget, QTextEdit, QTableWidget { background: #1e1e1e; border: 1px solid #2e2e2e; }
            QPushButton { background: #2a2a2a; border: 1px solid #333; padding: 6px; }
            QPushButton:hover { background: #333333; }
            QLineEdit { background: #1b1b1b; border: 1px solid #333; color: #e0e0e0; padding: 4px; }
        """)

        # Créer fichiers base si non présents
        if not os.path.exists(self.BASE_SCEN_FILE):
            with open(self.BASE_SCEN_FILE, "w", encoding="utf-8") as f:
                json.dump(agent_actions.scenarios, f, indent=2, ensure_ascii=False)

        if not os.path.exists(self.BASE_ACT_FILE):
            with open(self.BASE_ACT_FILE, "w", encoding="utf-8") as f:
                json.dump(agent_actions.actions, f, indent=2, ensure_ascii=False)

        # Créer fichiers utilisateur si non présents
        if not os.path.exists(self.USER_SCEN_FILE):
            with open(self.USER_SCEN_FILE, "w", encoding="utf-8") as f:
                json.dump({}, f, indent=2, ensure_ascii=False)

        if not os.path.exists(self.USER_ACT_FILE):
            with open(self.USER_ACT_FILE, "w", encoding="utf-8") as f:
                json.dump({}, f, indent=2, ensure_ascii=False)

        self._build_menu()
        self._build_main()

        self.base_scenarios = set(agent_actions.scenarios.keys())
        import copy
        self.original_base_scenarios = copy.deepcopy(agent_actions.scenarios)
        self.original_base_actions = copy.deepcopy(agent_actions.actions)

        self.load_user_data()
        self.load_scenarios_list()

    # --- Chargement des scénarios utilisateur ---
    def load_user_data(self):
        try:
            with open(self.USER_SCEN_FILE, "r", encoding="utf-8") as f:
                self.user_scenarios = json.load(f)
        except Exception:
            self.user_scenarios = {}

        try:
            with open(self.USER_ACT_FILE, "r", encoding="utf-8") as f:
                self.user_actions = json.load(f)
        except Exception:
            self.user_actions = {}
    def save_user_data(self):
        try:
            with open(self.USER_SCEN_FILE, "w", encoding="utf-8") as f:
                json.dump(self.user_scenarios, f, indent=2, ensure_ascii=False)
            with open(self.USER_ACT_FILE, "w", encoding="utf-8") as f:
                json.dump(self.user_actions, f, indent=2, ensure_ascii=False)

            # Fenêtre nodale pour confirmer la sauvegarde
            QMessageBox.information(
                self,
                "Sauvegarde réussie",
                "Les scénarios et actions utilisateur ont été sauvegardés avec succès."
            )

        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Impossible de sauvegarder les données utilisateur : {e}")

    # --- Menu ---
    def _build_menu(self):
        menubar = self.menuBar()
        file_menu = menubar.addMenu("&Fichier")

        load_action = QAction("Recharger scénarios", self)
        load_action.triggered.connect(self.load_scenarios_list)
        file_menu.addAction(load_action)

        save_action = QAction("Sauvegarder actions utilisateur", self)
        save_action.triggered.connect(self.save_user_data)
        file_menu.addAction(save_action)

        exit_action = QAction("Quitter", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        reset_action = QAction("Réinitialiser scénarios de base", self)
        reset_action.triggered.connect(self.reset_base_scenarios)
        file_menu.addAction(reset_action)

        help_menu = menubar.addMenu("&Aide")
        about_action = QAction("À propos", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)

    # --- Main UI ---
    def _build_main(self):
        # Left: liste des scenarios
        self.scenario_list = QListWidget()
        self.scenario_list.itemClicked.connect(self.on_scenario_selected)
        left_layout = QVBoxLayout()
        left_layout.addWidget(QLabel("Scénarios"))
        left_layout.addWidget(self.scenario_list)
        btn_new = QPushButton("Nouveau scénario")
        btn_new.clicked.connect(self.create_new_scenario)
        left_layout.addWidget(btn_new)
        btn_delete = QPushButton("Supprimer scénario")
        btn_delete.clicked.connect(self.delete_scenario)
        left_layout.addWidget(btn_delete)
        left_widget = QWidget()
        left_widget.setLayout(left_layout)

        # Middle: éditeur
        self.scenario_name_edit = QLineEdit()
        self.scenario_name_edit.setPlaceholderText("Nom du scénario")
        self.scenario_actions_edit = QTextEdit()
        self.scenario_actions_edit.setPlaceholderText("Liste d'actions (JSON)")
        self.action_detail_edit = QTextEdit()
        self.action_detail_edit.setPlaceholderText("Détails actions (JSON)")
        btn_save_scenario = QPushButton("Sauvegarder scénario")
        btn_save_scenario.clicked.connect(self.save_scenario_from_editor)
        middle_layout = QVBoxLayout()
        middle_layout.addWidget(QLabel("Nom du scénario"))
        middle_layout.addWidget(self.scenario_name_edit)
        middle_layout.addWidget(QLabel("Séquence d'actions (JSON)"))
        middle_layout.addWidget(self.scenario_actions_edit, stretch=1)
        middle_layout.addWidget(QLabel("Actions (détail)"))
        middle_layout.addWidget(self.action_detail_edit, stretch=2)
        middle_layout.addWidget(btn_save_scenario)
        middle_widget = QWidget()
        middle_widget.setLayout(middle_layout)

        # Right: contrôle + logs
        self.run_button = QPushButton("Lancer scénario")
        self.run_button.clicked.connect(self.start_scenario)
        self.stop_button = QPushButton("Arrêter (force)")
        self.stop_button.clicked.connect(self.stop_scenario)
        self.stop_button.setEnabled(False)
        self.logs_table = QTableWidget()
        self.logs_table.setColumnCount(0)
        btn_refresh_logs = QPushButton("Charger logs")
        btn_refresh_logs.clicked.connect(self.load_logs_db)
        self.db_table_select = QComboBox()
        self.db_table_select.currentTextChanged.connect(self.load_logs_db_table)
        self.output_area = QTextEdit()
        self.output_area.setReadOnly(True)
        btn_clear_output = QPushButton("Vider sortie")
        btn_clear_output.clicked.connect(self.clear_output)
        right_layout = QVBoxLayout()
        right_layout.addWidget(QLabel("Contrôle"))
        right_layout.addWidget(self.run_button)
        right_layout.addWidget(self.stop_button)
        right_layout.addWidget(QLabel("Logs DB"))
        right_layout.addWidget(self.db_table_select)
        right_layout.addWidget(btn_refresh_logs)
        right_layout.addWidget(self.logs_table, stretch=1)
        right_layout.addWidget(QLabel("Sortie / Résultat"))
        right_layout.addWidget(self.output_area, stretch=2)
        right_layout.addWidget(btn_clear_output)
        right_widget = QWidget()
        right_widget.setLayout(right_layout)

        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(left_widget)
        splitter.addWidget(middle_widget)
        splitter.addWidget(right_widget)
        splitter.setSizes([200, 500, 500])
        container = QWidget()
        main_layout = QVBoxLayout()
        main_layout.addWidget(splitter)
        container.setLayout(main_layout)
        self.setCentralWidget(container)

    def clear_output(self):
        self.output_area.clear()

    # --- Scénarios ---
    def load_scenarios_list(self):
        self.scenario_list.clear()
        all_scenarios = {}
        all_scenarios.update(agent_actions.scenarios)
        all_scenarios.update(self.user_scenarios)
        try:
            for scen_name in all_scenarios.keys():
                item = QListWidgetItem(scen_name)
                if scen_name in agent_actions.scenarios:
                    item.setForeground(Qt.white)
                    item.setToolTip("Scénario de base")
                else:
                    item.setForeground(Qt.green)
                    item.setToolTip("Scénario utilisateur")
                self.scenario_list.addItem(item)
            self.statusBar().showMessage("Scénarios chargés")
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Impossible de charger scenarios: {e}")

    def on_scenario_selected(self, item):
        scen = item.text()
        self.scenario_name_edit.setText(scen)
        seq = self.user_scenarios.get(scen) or agent_actions.scenarios.get(scen) or []
        self.scenario_actions_edit.setPlainText(json.dumps(seq, indent=2, ensure_ascii=False))
        merged = {}
        for name in seq:
            if name in self.user_actions:
                merged[name] = self.user_actions[name]
            elif name in agent_actions.actions:
                merged[name] = agent_actions.actions[name]
        if merged:
            self.action_detail_edit.setPlainText(json.dumps(merged, indent=2, ensure_ascii=False))
        else:
            self.action_detail_edit.setPlainText(json.dumps(agent_actions.actions, indent=2, ensure_ascii=False))

    def create_new_scenario(self):
        base_name = "NEW_SCENARIO"
        i = 1
        while base_name + f"_{i}" in self.user_scenarios or base_name + f"_{i}" in agent_actions.scenarios:
            i += 1
        new_name = base_name + f"_{i}"
        self.user_scenarios[new_name] = []
        self.load_scenarios_list()
        items = self.scenario_list.findItems(new_name, Qt.MatchExactly)
        if items:
            self.scenario_list.setCurrentItem(items[0])
            self.scenario_name_edit.setText(new_name)
            self.scenario_actions_edit.setPlainText("[]")
            self.action_detail_edit.clear()

    def delete_scenario(self):
        item = self.scenario_list.currentItem()
        if not item:
            QMessageBox.warning(self, "Suppression", "Aucun scénario sélectionné.")
            return
        scen = item.text()
        confirm = QMessageBox.question(
            self, "Confirmer suppression",
            f"Voulez-vous vraiment supprimer le scénario '{scen}' ?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if confirm != QMessageBox.Yes:
            return
        try:
            if scen in self.user_scenarios:
                del self.user_scenarios[scen]
                # supprimer actions utilisateur liées
                # NOTE: actions partagées ne seront pas supprimées
            self.load_scenarios_list()
            self.scenario_name_edit.clear()
            self.scenario_actions_edit.clear()
            self.action_detail_edit.clear()
            QMessageBox.information(self, "Supprimé", f"Scénario '{scen}' supprimé.")
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Impossible de supprimer le scénario : {e}")

    def reset_base_scenarios(self):
        confirm = QMessageBox.question(
            self,
            "Réinitialiser",
            "Tous les scénarios modifiés et créés seront supprimés.\nLes scénarios d'origine seront restaurés.\nContinuer ?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if confirm != QMessageBox.Yes:
            return
        try:
            with open(self.BASE_SCEN_FILE, "r", encoding="utf-8") as f:
                original_scenarios = json.load(f)
            with open(self.BASE_ACT_FILE, "r", encoding="utf-8") as f:
                original_actions = json.load(f)
            agent_actions.scenarios = original_scenarios
            agent_actions.actions = original_actions
            # supprimer tous les scénarios utilisateurs
            self.user_scenarios = {}
            self.user_actions = {}
            self.save_user_data()
            self.load_scenarios_list()
            QMessageBox.information(self, "Réinitialisé", "Scénarios de base restaurés, scénarios utilisateurs supprimés.")
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Impossible de réinitialiser : {e}")

    def save_scenario_from_editor(self):
        name = self.scenario_name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "Attention", "Donne un nom au scénario.")
            return
        try:
            # Lire la séquence d'actions
            seq_text = self.scenario_actions_edit.toPlainText()
            seq = json.loads(seq_text)
            if not isinstance(seq, list):
                QMessageBox.warning(self, "Format", "La séquence doit être une liste JSON d'actions.")
                return

            # Popup de confirmation avant sauvegarde
            confirm = QMessageBox.question(
                self,
                "Confirmer sauvegarde",
                f"Voulez-vous sauvegarder le scénario '{name}' et ses actions associées ?",
                QMessageBox.Yes | QMessageBox.No
            )
            if confirm != QMessageBox.Yes:
                return

            # Sauvegarder dans mémoire utilisateur
            self.user_scenarios[name] = seq

            try:
                details = json.loads(self.action_detail_edit.toPlainText())
                if isinstance(details, dict):
                    for k, v in details.items():
                        self.user_actions[k] = v
            except Exception:
                pass

            # Sauvegarder les fichiers utilisateur
            self.save_user_data()

            # Rafraîchir la liste
            self.load_scenarios_list()

            # Fenêtre modale succès
            QMessageBox.information(
                self,
                "Sauvegarde réussie",
                f"Le scénario '{name}' et ses actions ont été sauvegardés avec succès."
            )

        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Impossible de sauvegarder le scénario : {e}")

    # --- Execution des scenarios ---
    def start_scenario(self):
        scen = self.scenario_name_edit.text().strip()
        if not scen:
            QMessageBox.warning(self, "Attention", "Sélectionne un scénario à lancer.")
            return
        if self.worker and self.worker.isRunning():
            QMessageBox.warning(self, "En cours", "Un scénario est déjà en cours.")
            return
        self.output_area.clear()
        self.worker = ScenarioWorker(scen)
        # on passe les scénarios utilisateurs au worker
        self.worker.user_scenarios = self.user_scenarios
        self.worker.user_actions = self.user_actions
        self.worker.progress.connect(self.append_output)
        self.worker.finished_signal.connect(self.on_worker_finished)
        self.worker.error_signal.connect(self.on_worker_error)
        self.worker.start()
        self.run_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.statusBar().showMessage(f"Lancement du scénario {scen}")

    def stop_scenario(self):
        if not self.worker:
            return
        if self.worker.isRunning():
            res = QMessageBox.question(
                self,
                "Arrêter",
                "L'arrêt forcé termine brutalement le thread. Continuer ?",
            )
            if res == QMessageBox.Yes:
                try:
                    try:
                        self.worker.requestInterruption()
                    except Exception:
                        pass
                    self.worker.terminate()
                    self.worker.wait(2000)
                    self.append_output("\n[!] Thread terminé de force.\n")
                except Exception as e:
                    self.append_output(f"\n[!] Erreur lors de l'arrêt: {e}\n")
        self.run_button.setEnabled(True)
        self.stop_button.setEnabled(False)

    def append_output(self, txt):
        self.output_area.append(txt)

    def on_worker_finished(self, out):
        self.append_output("\n===== FIN DU SCÉNARIO =====\n")
        self.append_output(out)
        self.run_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.statusBar().showMessage("Scénario terminé.")

    def on_worker_error(self, tb):
        self.append_output("\n===== ERREUR DURANT L'EXÉCUTION =====\n")
        self.append_output(tb)
        self.run_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.statusBar().showMessage("Erreur durant l'exécution. Voir sortie.")

    # --- Logs DB ---
    def load_logs_db(self):
        db_path = os.path.join(os.getcwd(), "logs.db")
        if not os.path.exists(db_path):
            QMessageBox.warning(self, "Logs", f"Fichier logs.db introuvable à {db_path}")
            return
        try:
            conn = sqlite3.connect(db_path)
            cur = conn.cursor()
            cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;")
            tables = [r[0] for r in cur.fetchall()]
            self.db_table_select.clear()
            self.db_table_select.addItems(tables)
            conn.close()
            self.statusBar().showMessage("Base logs.db chargée")
            if tables:
                self.load_logs_db_table(tables[0])
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Impossible de lire logs.db: {e}")

    def load_logs_db_table(self, table_name):
        db_path = os.path.join(os.getcwd(), "logs.db")
        if not os.path.exists(db_path):
            return
        try:
            conn = sqlite3.connect(db_path)
            cur = conn.cursor()
            # récupérer les colonnes
            cur.execute(f"PRAGMA table_info('{table_name}')")
            cols = [c[1] for c in cur.fetchall()]
            # récupérer les dernières 200 lignes
            cur.execute(f"SELECT * FROM '{table_name}' ORDER BY rowid DESC LIMIT 200")
            rows = cur.fetchall()
            conn.close()

            self.logs_table.clear()
            self.logs_table.setColumnCount(len(cols))
            self.logs_table.setHorizontalHeaderLabels(cols)
            self.logs_table.setRowCount(len(rows))
            for r_idx, row in enumerate(rows):
                for c_idx, val in enumerate(row):
                    item = QTableWidgetItem(str(val))
                    self.logs_table.setItem(r_idx, c_idx, item)
            self.statusBar().showMessage(f"Affichage table {table_name} (dernières {len(rows)} lignes)")
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Impossible d'afficher la table {table_name}: {e}")

    # --- À propos ---
    def show_about(self):
        QMessageBox.information(self, "À propos", "Caldera Controller GUI — prototype\nFait avec PyQt5\nAttention: modifications sauvegardées dans les fichiers Bonjour.")

def main():
    app = QApplication(sys.argv)
    w = MainWindow()
    w.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()

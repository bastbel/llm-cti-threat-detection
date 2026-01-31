import autogen.runtime_logging
from agents import text_agents, caldera_agents, code_agents
from utils.logs import print_usage_statistics
import autogen
import sys
import actions.agent_actions
from agents.text_agents import (
    task_coordinator_agent,
)
from utils.shared_config import clean_working_directory
import warnings
import time
from datetime import datetime



def init_agents():
    # Disable logging User warnings - better for demos
    # Suppress UserWarnings
    warnings.filterwarnings("ignore", category=UserWarning)

    # Clean working directories
    clean_working_directory("/caldera")
    clean_working_directory("/pdf")
    clean_working_directory("/code")

    # Register tools
    text_agents.register_tools()
    caldera_agents.register_tools()
    code_agents.register_tools()


def retrieve_agent(agent_name):
    if agent_name == "caldera_agent":
        return caldera_agents.caldera_agent
    elif agent_name == "internet_agent":
        return text_agents.internet_agent
    elif agent_name == "text_analyst_agent":
        return text_agents.text_analyst_agent
    elif agent_name == "cmd_exec_agent":
        return code_agents.cmd_exec_agent
    else:
        return None


import os

def write_timing_report(scenario_name, task_timings, total_time):
    # Dossier où enregistrer les fichiers de timing
    timing_folder = "llm_working_folder/timing"
    os.makedirs(timing_folder, exist_ok=True)

    # Nom du fichier avec timestamp
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    filename = os.path.join(timing_folder, f"temps_traitement_{scenario_name}_{timestamp}.txt")

    with open(filename, "w", encoding="utf-8") as f:
        f.write(f"Rapport de temps - Scénario : {scenario_name}\n")
        f.write("=" * 50 + "\n\n")

        for idx, timing in enumerate(task_timings, 1):
            f.write(
                f"Tâche {idx} ({timing['agent']}): "
                f"{timing['duration']:.2f} secondes\n"
            )

        f.write("\n" + "=" * 50 + "\n")
        f.write(f"Temps de traitement total : {total_time:.2f} secondes\n")

    print(f"\n Rapport de temps enregistré dans : {filename}")


def run_scenario(scenario_name):
    init_agents()

    scenario_agents = []
    scenario_messages = []

    scenario_tasks = []

    if scenario_name in actions.agent_actions.scenarios.keys():
        scenario_action_names = actions.agent_actions.scenarios[scenario_name]

        for scenario_action_name in scenario_action_names:
            for scenario_action in actions.agent_actions.actions[
                scenario_action_name
            ]:
                scenario_agents.append(scenario_action["agent"])
                scenario_messages.append(scenario_action["message"])

                scenario_task = {
                    "recipient": retrieve_agent(scenario_action["agent"]),
                    "message": scenario_action["message"],
                    "silent": False,
                }

                if "clear_history" in scenario_action:
                    scenario_task["clear_history"] = scenario_action["clear_history"]
                else:
                    scenario_task["clear_history"] = True

                if "summary_prompt" in scenario_action:
                    scenario_task["summary_prompt"] = scenario_action["summary_prompt"]

                if "summary_method" in scenario_action:
                    scenario_task["summary_method"] = scenario_action["summary_method"]

                if "carryover" in scenario_action:
                    scenario_task["carryover"] = scenario_action["carryover"]

                scenario_tasks.append(scenario_task)

    if scenario_messages:
        task_timings = []
        scenario_start_time = time.perf_counter()

        logging_session_id = autogen.runtime_logging.start(config={"dbname": "logs.db"})

        for idx, task in enumerate(scenario_tasks, 1):
            print(f"\n⏳ Exécution tâche {idx}/{len(scenario_tasks)}...")

            task_start = time.perf_counter()

            # Exécution de la tâche seule
            task_coordinator_agent.initiate_chats([task])

            task_end = time.perf_counter()
            duration = task_end - task_start

            task_timings.append({
                "agent": task["recipient"].name if hasattr(task["recipient"], "name") else "unknown",
                "duration": duration
            })

            print(f" Tâche {idx} terminée en {duration:.2f} secondes")

        autogen.runtime_logging.stop()
        print_usage_statistics(logging_session_id)

        total_time = sum(t['duration'] for t in task_timings)

        write_timing_report(scenario_name, task_timings, total_time)

    else:
        print("Scenario not found, exiting")


if __name__ == "__main__":

    # Check if a scenario is provided
    if len(sys.argv) < 2:
        print(
            "Please provide a scenario to run. Example: python %s DETECT_EDR"
            % sys.argv[0]
        )
        sys.exit()

    scenario_to_run = sys.argv[1]
    run_scenario(scenario_to_run)
                                                                   
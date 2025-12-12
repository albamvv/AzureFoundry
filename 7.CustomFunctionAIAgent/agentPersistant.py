import os
import sys
from dotenv import load_dotenv

from azure.identity import ClientSecretCredential
from azure.ai.agents import AgentsClient
from azure.ai.agents.models import MessageRole


def load_config() -> dict:
    """Carga y valida las variables críticas del entorno."""
    load_dotenv()

    config = {
        "project_endpoint": os.getenv("AZURE_AI_PROJECT_ENDPOINT"),
        "agent_id": os.getenv("AZURE_AI_AGENT_ID"),
        "tenant_id": os.getenv("AZURE_TENANT_ID"),
        "client_id": os.getenv("AZURE_CLIENT_ID"),
        "client_secret": os.getenv("AZURE_CLIENT_SECRET"),
    }

    missing = [k for k, v in config.items() if not v]
    if missing:
        raise RuntimeError(f"Faltan variables en .env: {missing}")

    return config


def clear_console() -> None:
    os.system("cls" if os.name == "nt" else "clear")


def main() -> None:
    clear_console()

    try:
        cfg = load_config()
    except RuntimeError as e:
        print(f"[ERROR] {e}")
        sys.exit(1)

    # ─────────────────────────────────────────────────────────────
    # Autenticación (Service Principal)
    # ─────────────────────────────────────────────────────────────
    credential = ClientSecretCredential(
        tenant_id=cfg["tenant_id"],
        client_id=cfg["client_id"],
        client_secret=cfg["client_secret"],
    )

    # ─────────────────────────────────────────────────────────────
    # Cliente de Azure AI Agents (Foundry)
    # ─────────────────────────────────────────────────────────────
    agent_client = AgentsClient(
        endpoint=cfg["project_endpoint"],
        credential=credential,
    )

    with agent_client:
        # Obtener agente existente por ID
        agent = agent_client.get_agent(cfg["agent_id"])
        print(f"✅ Conectado al agente: {agent.name} ({agent.id})\n")
        print("Comandos:")
        print("  - 'reset' → nuevo hilo de conversación")
        print("  - 'quit'  → salir\n")

        # Crear primer hilo (thread)
        thread = agent_client.threads.create()

        while True:
            user_input = input("🧑 > ").strip()

            if not user_input:
                continue

            if user_input.lower() == "quit":
                print("\nSaliendo...")
                break

            if user_input.lower() == "reset":
                thread = agent_client.threads.create()
                print("\n🔄 Nuevo hilo de conversación iniciado\n")
                continue

            # Enviar mensaje del usuario
            agent_client.messages.create(
                thread_id=thread.id,
                role=MessageRole.USER,
                content=user_input,
            )

            # Lanzar ejecución del agente
            run = agent_client.runs.create_and_process(
                thread_id=thread.id,
                agent_id=agent.id,
            )

            if run.status == "failed":
                print(f"\n❌ Run failed: {run.last_error}\n")
                continue

            # Leer el último mensaje del agente
            last_msg = agent_client.messages.get_last_message_text_by_role(
                thread_id=thread.id,
                role=MessageRole.AGENT,
            )

            if last_msg:
                # last_msg.text.value depende de la versión del SDK;
                # si falla, prueba simplemente: print(last_msg)
                try:
                    print(f"\n🤖 {last_msg.text.value}\n")
                except AttributeError:
                    print(f"\n🤖 {last_msg}\n")


if __name__ == "__main__":
    main()

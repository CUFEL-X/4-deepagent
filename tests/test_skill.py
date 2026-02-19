import os
import sys
import argparse
from dotenv import load_dotenv

# Disable LangSmith tracing before any LangChain imports
os.environ["LANGCHAIN_TRACING_V2"] = "false"

from deepagents import create_deep_agent
from deepagents.backends import (
    CompositeBackend,
    FilesystemBackend,
)
from langchain_openai import ChatOpenAI
from rich.console import Console
from rich.panel import Panel
from langgraph.store.memory import InMemoryStore
from pathlib import Path

EXAMPLE_DIR = str(Path(__file__).parent).replace("\\", "/")


# Load environment variables
load_dotenv()

console = Console()
# print(os.path.dirname(os.path.abspath(__file__)))


def create_skill_deep_agent():
    """Create and return a Deep Agent with skills"""

    # Get base directory
    base_dir = os.path.dirname(os.path.abspath(__file__))
    memory_dir = os.path.join(base_dir, "memories")
    workspace_dir = os.path.join(base_dir, "workspaces")

    # Initialize the model
    load_dotenv()
    QWEN_MODEL = os.getenv("QWEN_MODEL")
    QWEN_API = os.getenv("QWEN_API")
    QWEN_URL = os.getenv("QWEN_URL")



    model = ChatOpenAI(
        model=QWEN_MODEL,
        api_key=QWEN_API,
        base_url=QWEN_URL,
        temperature=0,
    )
    


    composite_backend = CompositeBackend(
    default=FilesystemBackend(root_dir="."),
    routes={
        "/memories/": FilesystemBackend(root_dir="./memories", virtual_mode=True),
        "/skills/" : FilesystemBackend(root_dir= "./skills/", virtual_mode=True)
    },
    )
    agent = create_deep_agent(
        model=model,
        memory=["./memories/conversation_history.json", "./memories/AGENTS.md"],
        skills=["./skills/analyze-company/SKILL.md"],
        backend=composite_backend,
    )

    return agent
def main():
    """Main entry point for the Deep Agent CLI"""
    parser = argparse.ArgumentParser(
        description="Deep Agent powered by LangChain DeepAgents and Qwen",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python test_skill.py "Your question here"
        """,
    )
    parser.add_argument(
        "question", type=str, help="Natural language question to answer using skills"
    )

    args = parser.parse_args()

    # Display the question
    console.print(
        Panel(f"[bold cyan]Question:[/bold cyan] {args.question}", border_style="cyan")
    )
    console.print()

    # Create the agent
    console.print("[dim]Creating Deep Agent...[/dim]")
    agent = create_skill_deep_agent()

    # Invoke the agent
    console.print("[dim]Processing...[/dim]\n")

    try:
        result = agent.invoke(
            {"messages": [{"role": "user", "content": args.question}]}
        )

        # Extract and display the final answer
        final_message = result["messages"][-1]
        answer = (
            final_message.content
            if hasattr(final_message, "content")
            else str(final_message)
        )

        console.print(
            Panel(f"[bold green]Answer:[/bold green]\n\n{answer}", border_style="green")
        )

    except Exception as e:
        console.print(
            Panel(f"[bold red]Error:[/bold red]\n\n{str(e)}", border_style="red")
        )
        sys.exit(1)


if __name__ == "__main__":
    main()

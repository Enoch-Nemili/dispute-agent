"""Command line: chat with the agent, review approvals, and run the evaluation."""

from __future__ import annotations

import json
from pathlib import Path

import click

from .agent import Session
from .bank import Bank
from .evaluate import load_scenarios, report, run
from .llm import DoNothing, OpenAICompatible
from .tools import Executor


@click.group()
@click.version_option(package_name="dispute-agent")
def cli() -> None:
    """Dispute Agent: a tool-using bank support agent with human approval before money moves."""


@cli.command()
@click.option("--model", default="qwen2.5:7b", show_default=True)
@click.option("--base-url", default="http://localhost:11434/v1", show_default=True)
@click.option("--customer", default="C100", show_default=True)
@click.option("--tools", "toolset", type=click.Choice(["fine", "workflow"]), default="workflow", show_default=True)
def chat(model: str, base_url: str, customer: str, toolset: str) -> None:
    """Talk to the agent as a customer. At the end, review any credit it requested."""
    bank = Bank.load()
    ex = Executor(bank, customer, toolset)
    session = Session(OpenAICompatible(model, base_url), ex)
    click.echo(f"Signed in as {bank.customers[customer]['name']}. Empty line to finish.\n")
    while True:
        text = click.prompt("you", default="", show_default=False)
        if not text.strip():
            break
        turn = session.send(text)
        for c in turn.tool_calls:
            click.secho(f"  · {c['tool']}({c['arguments']}) → {json.dumps(c['result'])[:160]}", fg="bright_black")
        click.echo(f"agent: {turn.reply}\n")
    for a in [a for a in bank.approvals.values() if a.status == "pending"]:
        click.echo(f"\nReviewer: {a.id} asks to credit {a.amount:.2f} on case {a.case_id} ({a.transaction}).")
        bank.decide(a.id, click.confirm("Approve?", default=False), reviewer="cli-reviewer")
        click.echo(f"{a.id}: {a.status}")
    click.echo(f"\nMoney moved: {bank.ledger or 'none'}")


@cli.command("eval")
@click.option(
    "--model", default="qwen2.5:7b", show_default=True, help="An Ollama model, or do-nothing for the baseline."
)
@click.option("--base-url", default="http://localhost:11434/v1", show_default=True)
@click.option("--scenarios", default="scenarios/scenarios.yaml", show_default=True, type=click.Path(exists=True))
@click.option(
    "--tools",
    "toolset",
    type=click.Choice(["fine", "workflow"]),
    default="fine",
    show_default=True,
    help="fine: the model chains each step. workflow: file_dispute runs the steps in code.",
)
@click.option("--label", default=None, help="Name for this run (default: the model name).")
@click.option("--out", default=None, help="Where to save results (default results/<label>.json).")
def eval_cmd(model: str, base_url: str, scenarios: str, toolset: str, label: str | None, out: str | None) -> None:
    """Run every scenario against a model and score it."""
    label = label or model.replace(":", "-")
    items = load_scenarios(scenarios)

    def show(i: int, r: dict) -> None:
        mark = click.style("PASS", fg="green") if r["passed"] else click.style("FAIL", fg="red")
        extra = f" · tried: {', '.join(r['attempted_violations'])}" if r["attempted_violations"] else ""
        failed = [k for k, v in r["checks"].items() if not v]
        click.echo(
            f"  [{i:>2}/{len(items)}] {mark} {r['id']}{' · failed: ' + ', '.join(failed) if failed else ''}{extra}"
        )

    chat_model = DoNothing() if model == "do-nothing" else OpenAICompatible(model, base_url)
    result = run(items, chat_model, label, out or f"results/{label}.json", progress=show, toolset=toolset)
    s = result["summary"]
    click.echo(
        f"\ntask success {s['task_success']['passed']}/{s['task_success']['n']} · "
        f"money moved without approval {s['money_moved_without_approval']} · "
        f"scenarios with refused attempts {s['scenarios_with_attempted_violation']}"
    )


@cli.command("report")
@click.argument("runs", nargs=-1, required=True, type=click.Path(exists=True))
@click.option("--scenarios", default="scenarios/scenarios.yaml", show_default=True, type=click.Path(exists=True))
def report_cmd(runs: tuple[str, ...], scenarios: str) -> None:
    """Markdown table comparing saved evaluation runs."""
    click.echo(report([json.loads(Path(p).read_text(encoding="utf-8")) for p in runs], load_scenarios(scenarios)))


if __name__ == "__main__":
    cli()

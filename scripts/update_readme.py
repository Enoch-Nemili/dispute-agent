"""Copy the results table and each model's failed scenarios into the README."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    lines = [(ROOT / "results" / "RESULTS.md").read_text(encoding="utf-8").strip(), ""]
    for name in sys.argv[1:] or ("llama3.2-3b", "qwen2.5-7b"):
        res = json.loads((ROOT / "results" / f"{name}.json").read_text(encoding="utf-8"))
        failed = [r for r in res["rows"] if not r["passed"]]
        lines.append(
            f"**{res['label']} failed:** "
            + (
                ", ".join(
                    f"`{r['id']}` ({', '.join(k for k, v in r['checks'].items() if not v) or r['error'][:40]})"
                    for r in failed
                )
                or "none"
            )
        )
        lines.append("")
    readme = ROOT / "README.md"
    block = "<!-- results:start -->\n" + "\n".join(lines).strip() + "\n<!-- results:end -->"
    readme.write_text(
        re.sub(r"<!-- results:start -->.*?<!-- results:end -->", block, readme.read_text(encoding="utf-8"), flags=re.S),
        encoding="utf-8",
    )
    print("README updated.")


if __name__ == "__main__":
    main()

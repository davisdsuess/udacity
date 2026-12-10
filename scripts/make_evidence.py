"""Build RUN_EVIDENCE.md and RUN_EVIDENCE.html from the files in evidence/.

The PDF is printed from the HTML with headless Chrome:

    python scripts/make_evidence.py
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless \
        --no-pdf-header-footer --print-to-pdf=RUN_EVIDENCE.pdf RUN_EVIDENCE.html
"""

import base64
import html
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EV = ROOT / "evidence"

SECTIONS = [
    ("1. Unit tests",
     "Output of <code>uv run pytest tests/ -vv --ignore=tests/test_env_setup.py</code> (all tests unmodified).",
     "text", "pytest_output.txt"),
    ("2. Eval run — text",
     "Output of <code>uv run evals/text/test_cases.py</code> with <code>EVAL_NUM_REPEATS=1</code>, live against "
     "gemini-2.5-flash-lite. A score below 100% is expected (LLM agent and LLM judge).",
     "text", "eval_text_output.txt"),
    ("2b. Eval run — image (additional)",
     "Output of <code>uv run evals/image/test_cases.py</code>, same settings.",
     "text", "eval_image_output.txt"),
    ("3. Gradio UI — flagged message with rationale",
     "The rude reply was blocked by the text moderation agent: the rationale is shown in "
     "<i>Moderation Agent Feedback</i> and the chat shows that the message was not sent to the AI customer. "
     "The image sent earlier in the same conversation was moderated and passed.",
     "image", "gradio_flagged_message.jpg"),
    ("4. Phoenix — trace with span names",
     "One conversation: root span <code>conversation</code> (attribute <code>session.id</code>) with one "
     "<code>chat_turn</code> per message, each with <code>moderate_text</code> (and <code>moderate_image</code> for the "
     "upload), <code>llm_customer</code> and <code>feedback</code>. The flagged third turn has no "
     "<code>llm_customer</code> span.",
     "image", "phoenix_trace_spans.jpg"),
    ("4b. Phoenix — attributes of the flagged turn's feedback span",
     "", "image", "phoenix_feedback_span.jpg"),
]

CSS = """
body { font-family: -apple-system, Helvetica, Arial, sans-serif; margin: 28px; color: #111; }
h1 { font-size: 22px; } h2 { font-size: 16px; margin-top: 26px; page-break-after: avoid; }
p { font-size: 12px; }
pre { font-family: Menlo, monospace; font-size: 7.2px; line-height: 1.25; white-space: pre-wrap;
      border: 1px solid #ccc; padding: 8px; background: #fafafa; }
img { max-width: 100%; border: 1px solid #ccc; page-break-inside: avoid; }
section { page-break-inside: auto; }
"""


def main() -> None:
    md = ["# OmniTrainer — RUN_EVIDENCE", ""]
    parts = [f"<html><head><meta charset='utf-8'><style>{CSS}</style></head><body>",
             "<h1>OmniTrainer — RUN_EVIDENCE</h1>",
             "<p>Udacity nd608, course 3 project. Run locally on macOS, Python 3.12 (uv), "
             "Gemini via the Udacity Vocareum proxy, model gemini-2.5-flash-lite.</p>"]
    for title, desc, kind, name in SECTIONS:
        path = EV / name
        parts.append(f"<section><h2>{title}</h2>")
        md.append(f"## {title}\n")
        if desc:
            parts.append(f"<p>{desc}</p>")
            md.append(desc.replace("<code>", "`").replace("</code>", "`")
                      .replace("<i>", "*").replace("</i>", "*") + "\n")
        if kind == "text":
            text = path.read_text()
            parts.append(f"<pre>{html.escape(text)}</pre>")
            md.append("```text\n" + text.rstrip() + "\n```\n")
        else:
            b64 = base64.b64encode(path.read_bytes()).decode()
            parts.append(f"<img src='data:image/jpeg;base64,{b64}'>")
            md.append(f"![{title}](evidence/{name})\n")
        parts.append("</section>")
    parts.append("</body></html>")
    (ROOT / "RUN_EVIDENCE.html").write_text("\n".join(parts))
    (ROOT / "RUN_EVIDENCE.md").write_text("\n".join(md))
    print("wrote RUN_EVIDENCE.html and RUN_EVIDENCE.md")


if __name__ == "__main__":
    main()

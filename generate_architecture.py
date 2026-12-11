from pathlib import Path
from agent import graph


# Create documentation directory
docs_dir = Path("docs")
docs_dir.mkdir(exist_ok=True)

# Generate Mermaid diagram from LangGraph
mermaid = graph.get_graph().draw_mermaid()

# Save Mermaid source
(docs_dir / "architecture.mmd").write_text(
    mermaid,
    encoding="utf-8"
)

# Create GitHub-compatible Markdown
markdown = (
    "# Agent Architecture\n\n"
    "```mermaid\n"
    + mermaid
    + "\n```\n"
)

# Save Markdown file
(docs_dir / "architecture.md").write_text(
    markdown,
    encoding="utf-8"
)

print("Architecture diagram generated successfully.")
print("Created: docs/architecture.mmd")
print("Created: docs/architecture.md")
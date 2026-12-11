from agent import graph

print("--- LangGraph Architecture ---")

mermaid = graph.get_graph().draw_mermaid()

print(mermaid)

with open(
    "graph.mmd",
    "w",
    encoding="utf-8"
) as file:
    file.write(mermaid)

print("\nGraph architecture saved to graph.mmd")
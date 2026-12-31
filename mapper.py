import ast
from pathlib import Path


def _module_name(path, root):
    rel = path.relative_to(root).with_suffix("")
    parts = list(rel.parts)
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def extract_imports(source):
    tree = ast.parse(source)
    imports = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.add(node.module.split(".")[0])
    return sorted(imports)


def build_dependency_graph(root):
    root_path = Path(root)
    files = sorted(p for p in root_path.rglob("*.py") if ".venv" not in p.parts)
    modules = {_module_name(p, root_path): p for p in files}
    top_level = {name.split(".")[0]: name for name in modules}

    graph = {name: [] for name in modules}
    for name, path in modules.items():
        source = path.read_text(encoding="utf-8")
        deps = set()
        for imp in extract_imports(source):
            if imp in modules and imp != name:
                deps.add(imp)
            elif imp in top_level and top_level[imp] != name:
                deps.add(top_level[imp])
        graph[name] = sorted(deps)
    return graph


def find_cycles(graph):
    state = {}  # 0/missing = unvisited, 1 = visiting, 2 = visited
    stack = []
    cycles = []

    def dfs(node):
        state[node] = 1
        stack.append(node)
        for nxt in graph.get(node, []):
            nxt_state = state.get(nxt, 0)
            if nxt_state == 1:
                idx = stack.index(nxt)
                cycles.append(stack[idx:] + [nxt])
            elif nxt_state == 0:
                dfs(nxt)
        stack.pop()
        state[node] = 2

    for node in sorted(graph):
        if state.get(node, 0) == 0:
            dfs(node)
    return cycles


def module_metrics(graph):
    in_deg = {node: 0 for node in graph}
    out_deg = {node: len(deps) for node, deps in graph.items()}
    for deps in graph.values():
        for dep in deps:
            if dep in in_deg:
                in_deg[dep] += 1
    return {node: {"in": in_deg[node], "out": out_deg[node]} for node in sorted(graph)}


def to_mermaid(graph):
    lines = ["graph TD"]
    for node in sorted(graph):
        deps = graph[node]
        if not deps:
            lines.append(f'    {node.replace(".", "_")}["{node}"]')
        for dep in deps:
            src_id = node.replace(".", "_")
            dst_id = dep.replace(".", "_")
            lines.append(f'    {src_id}["{node}"] --> {dst_id}["{dep}"]')
    return "\n".join(lines)

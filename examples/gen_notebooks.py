"""Regenerate .ipynb files from updated .py files."""
import json, re, os

EXAMPLES_DIR = os.path.dirname(os.path.abspath(__file__))

NOTEBOOK_TEMPLATE = {
    "cells": [],
    "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.10.0"},
    },
    "nbformat": 4,
    "nbformat_minor": 5,
}

MAPPING = {
    "01-basic-chat": "basic_chat.py",
    "02-streaming": "streaming.py",
    "03-non-streaming-vs-streaming": "latency_compare.py",
    "04-tool-calling": "tool_calling.py",
    "05-reasoning-mode": "reasoning_mode.py",
    "06-error-handling": "error_handling.py",
}

def py_to_notebook(py_path: str, nb_path: str) -> None:
    with open(py_path, "r", encoding="utf-8") as f:
        content = f.read()

    nb = dict(NOTEBOOK_TEMPLATE)
    nb["cells"] = []

    # Split by section headers (# ====...)
    sections = re.split(r'\n# =+\n# .+\n# =+\n', content)

    for i, section in enumerate(sections):
        section = section.strip()
        if not section:
            continue

        # First section: imports + create_client + helpers
        if i == 0:
            # Split docstring from code
            parts = section.split('"""')
            if len(parts) >= 3:
                doc = parts[1].strip()
                code = '"""'.join(parts[2:]).strip()
                if doc:
                    nb["cells"].append({
                        "cell_type": "markdown",
                        "metadata": {},
                        "source": [f"# {line}\n" for line in doc.split("\n")],
                    })
                if code:
                    nb["cells"].append({
                        "cell_type": "code",
                        "metadata": {},
                        "source": [f"{line}\n" for line in code.split("\n")],
                        "outputs": [],
                        "execution_count": None,
                    })
            else:
                nb["cells"].append({
                    "cell_type": "code",
                    "metadata": {},
                    "source": [f"{line}\n" for line in section.split("\n")],
                    "outputs": [],
                    "execution_count": None,
                })
        else:
            # Subsequent sections: function definitions
            # Extract function name from def xxx(...)
            func_match = re.search(r'def (\w+)\(', section)
            func_name = func_match.group(1) if func_match else f"Section {i}"

            # Split into docstring + code
            parts = section.split('"""')
            if len(parts) >= 3:
                doc = parts[1].strip()
                code = '"""'.join(parts[2:]).strip()
                if doc:
                    nb["cells"].append({
                        "cell_type": "markdown",
                        "metadata": {},
                        "source": [f"### {func_name}\n\n{doc}\n"],
                    })
                if code:
                    nb["cells"].append({
                        "cell_type": "code",
                        "metadata": {},
                        "source": [f"{line}\n" for line in code.split("\n")],
                        "outputs": [],
                        "execution_count": None,
                    })
            else:
                nb["cells"].append({
                    "cell_type": "code",
                    "metadata": {},
                    "source": [f"{line}\n" for line in section.split("\n")],
                    "outputs": [],
                    "execution_count": None,
                })

    # Remove consecutive empty cells
    nb["cells"] = [c for c in nb["cells"] if c["source"] and any(s.strip() for s in c["source"])]

    with open(nb_path, "w", encoding="utf-8") as f:
        json.dump(nb, f, ensure_ascii=False, indent=1)

    print(f"  Generated: {nb_path} ({len(nb['cells'])} cells)")

if __name__ == "__main__":
    print("Regenerating notebooks from updated .py files...")
    for folder, py_file in MAPPING.items():
        py_path = os.path.join(EXAMPLES_DIR, folder, py_file)
        nb_path = os.path.join(EXAMPLES_DIR, folder, py_file.replace(".py", ".ipynb"))
        if os.path.exists(py_path):
            py_to_notebook(py_path, nb_path)
        else:
            print(f"  SKIP: {py_path} not found")
    print("Done!")

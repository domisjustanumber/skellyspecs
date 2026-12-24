"""Draw the diagrams of `README.md` as SVG files in `images/`.

Each picture has one lane for each side, and its steps go from top to bottom. To change a picture, change its
`draw()` call and run the tool. Change the alt text in `README.md` too.

Usage:
    python tools/make_readme_diagrams.py
"""

import html
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "images"

PAD, GAP, ROW, TOP = 20, 14, 106, 84
INK, GREY, LINE = "#1f2328", "#57606a", "#57606a"
LANES = {"grey": ("#eceef1", "#5b5b67"), "green": ("#dff3ea", "#1f7a5c"), "blue": ("#e1ecfa", "#2a5fa5"), "purple": ("#ece6f8", "#6b4aa8")}
ROLES = {"C": ("Contributor", "#5b5b67"), "M": ("Maintainer", "#1f7a5c")}


def text(x, y, size, fill, content, anchor="middle", weight=400):
    return f'<text x="{x:g}" y="{y:g}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}" fill="{fill}">{html.escape(content)}</text>'


def draw(out, name, title, lanes, steps, edges):
    """`steps`: key -> (lane, row, role or None, title, lines). `edges`: (from, to, label, route); route `down` goes down first, `dash` is dashed."""
    width, box = (340, 276) if len(lanes) == 2 else (290, 252)
    full = 2 * PAD + len(lanes) * width + (len(lanes) - 1) * GAP
    high = TOP + (max(step[1] for step in steps.values()) + 1) * ROW + PAD
    mid = {key: (PAD + lane * (width + GAP) + width / 2, TOP + row * ROW + ROW / 2 - 4, 42 + 20 * len(lines))
           for key, (lane, row, _, _, lines) in steps.items()}
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {full} {high}" width="{full}" height="{high}" '
           f'font-family="Segoe UI, Helvetica, Arial, sans-serif" role="img" aria-label="{html.escape(title)}">',
           f"<title>{html.escape(title)}</title>",
           '<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto">'
           f'<path d="M0 0L10 5L0 10z" fill="{LINE}"/></marker></defs>',
           f'<rect width="{full}" height="{high}" rx="12" fill="#ffffff"/>']
    for index, (label, colour) in enumerate(lanes):
        x = PAD + index * (width + GAP)
        svg.append(f'<rect x="{x}" y="{PAD}" width="{width}" height="{high - 2 * PAD}" rx="10" fill="{LANES[colour][0]}"/>')
        svg.append(text(x + width / 2, PAD + 34, 19, LANES[colour][1], label, weight=700))
    for start, end, label, route in edges:
        (ax, ay, ah), (bx, by, bh) = mid[start], mid[end]
        side = 1 if bx > ax else -1
        if ax == bx:
            path, spot = f"M{ax:g} {ay + ah / 2:g}V{by - bh / 2 - 1:g}", (ax + 10, (ay + ah / 2 + by - bh / 2) / 2 + 5, "start")
        elif ay == by:
            path, spot = f"M{ax + side * box / 2:g} {ay:g}H{bx - side * (box / 2 + 1):g}", ((ax + bx) / 2, ay - 9, "middle")
        elif route == "down":
            path, spot = f"M{ax:g} {ay + ah / 2:g}V{by:g}H{bx - side * (box / 2 + 1):g}", ((ax + bx) / 2, by - 9, "middle")
        else:
            path, spot = f"M{ax + side * box / 2:g} {ay:g}H{bx:g}V{by - bh / 2 - 1:g}", (bx + side * 10, (ay + by - bh / 2) / 2 + 5, "start" if side > 0 else "end")
        dash = ' stroke-dasharray="6 5"' if route == "dash" else ""
        svg.append(f'<path d="{path}" fill="none" stroke="{LINE}" stroke-width="1.75"{dash} marker-end="url(#a)"/>')
        if label:
            svg.append(text(spot[0], spot[1], 15, GREY, label, spot[2]))
    for key, (lane, _, role, heading, lines) in steps.items():
        x, y, tall = mid[key]
        top, edge = y - tall / 2, ROLES[role][1] if role else LANES[lanes[lane][1]][1]
        svg.append(f'<rect x="{x - box / 2:g}" y="{top:g}" width="{box}" height="{tall}" rx="8" fill="#ffffff" stroke="{edge}" stroke-width="1.75"/>')
        svg.append(text(x, top + 28, 17, INK, heading, weight=600))
        svg += [text(x, top + 50 + 20 * number, 15, GREY, line) for number, line in enumerate(lines)]
        if role:  # the tag sits on the top edge, left of the arrow
            svg.append(f'<rect x="{x - box / 2 + 10:g}" y="{top - 10:g}" width="86" height="19" rx="9.5" fill="{edge}"/>')
            svg.append(text(x - box / 2 + 53, top + 4, 12.5, "#ffffff", ROLES[role][0], weight=600))
    (out / f"{name}.svg").write_text("\n".join([*svg, "</svg>", ""]), encoding="utf-8", newline="\n")


def main(out: Path = OUT) -> None:
    out.mkdir(parents=True, exist_ok=True)
    draw(out, "use-a-spec", "How a program uses a spec", [("Program", "purple"), ("skellyspecs", "blue")], {
        "launcher": (0, 0, None, "Test launcher", ["Gets the pinned commit"]),
        "suite": (1, 1, None, "Shared tests", ["The same for each program"]),
        "data": (1, 2, None, "Test data", ["Inputs and expected values"]),
        "adapter": (0, 2, None, "Adapter", ["Calls the code,", "holds no expected value"]),
        "code": (0, 3, None, "Package code", ["Knows nothing of the tests"]),
    }, [("launcher", "suite", "starts", "dash"), ("suite", "data", "reads", "dash"), ("suite", "adapter", "imports", ""), ("adapter", "code", "imports", "")])
    draw(out, "change-a-format", "Change a format", [("Contributor", "grey"), ("Maintainer", "green")], {
        "issue": (0, 0, None, "Open a “Spec change” issue", ["Search the open issues first"]),
        "label": (1, 1, None, "Add the label direction-ok", ["Or ask, or close with the reason"]),
        "pr": (0, 2, None, "Open a PR to skellyspecs", ["Text, decision, changelog, test"]),
        "ci": (1, 3, None, "Approve the CI run", ["Read the code first"]),
        "merge": (1, 4, None, "Review and merge", ["The change is accepted"]),
        "pin": (1, 5, None, "Move the pin in each program", ["Change its code in the same PR"]),
    }, [(a, b, "", "") for a, b in (("issue", "label"), ("label", "pr"), ("pr", "ci"), ("ci", "merge"), ("merge", "pin"))])
    three = [("Exporter", "grey"), ("skellyspecs", "blue"), ("skellytracker", "purple")]
    draw(out, "add-a-model", "Add a model", three, {
        "intake": (0, 0, "C", "Fill in the intake", ["Compare the model", "with the spec"]),
        "issue": (1, 1, "C", "Open an issue", ["The spec cannot describe it"]),
        "label": (1, 2, "M", "Add the label direction-ok", []),
        "spec": (1, 3, "C", "Open a spec PR", ["Text and test cases"]),
        "accept": (1, 4, "M", "Review and merge", ["Approve the CI run first"]),
        "pin": (2, 4, "M", "Move the pin", ["Add the code for the change"]),
        "sidecar": (0, 5, "C", "Make the sidecar", ["Run the checks"]),
        "upload": (0, 6, "C", "Upload the ONNX files", ["To Hugging Face"]),
        "pr": (2, 6, "C", "Open a model PR", ["Sidecar, intake,", "reference files"]),
        "ci": (2, 7, "M", "Approve the CI run", ["Read the code first"]),
        "merge": (2, 8, "M", "Review and merge", ["Run the model by hand,", "CI runs no model yet"]),
    }, [("intake", "issue", "Gap", ""), ("intake", "sidecar", "No gap", ""), ("issue", "label", "", ""), ("label", "spec", "", ""), ("spec", "accept", "", ""),
        ("accept", "pin", "", ""), ("pin", "sidecar", "", "down"), ("sidecar", "upload", "", ""), ("upload", "pr", "", ""), ("pr", "ci", "", ""), ("ci", "merge", "", "")])
    draw(out, "add-a-pipeline", "Add a pipeline or a node type", three, {
        "plan": (0, 0, "C", "Plan the pipeline", ["Its models merge first"]),
        "issue": (1, 1, "C", "Open an issue", ["For the new node type"]),
        "label": (1, 2, "M", "Add the label direction-ok", []),
        "spec": (1, 3, "C", "Open a node PR", ["Text and test cases"]),
        "accept": (1, 4, "M", "Review and merge", ["Approve the CI run first"]),
        "pin": (2, 4, "M", "Move the pin", ["Add the code of the node"]),
        "write": (0, 5, "C", "Write the pipeline file", ["Run the checks"]),
        "pr": (2, 6, "C", "Open a pipeline PR", ["The file, with its intake", "in the PR text"]),
        "ci": (2, 7, "M", "Approve the CI run", ["Read the code first"]),
        "merge": (2, 8, "M", "Review and merge", []),
    }, [("plan", "issue", "Node type missing", ""), ("plan", "write", "All node types exist", ""), ("issue", "label", "", ""), ("label", "spec", "", ""),
        ("spec", "accept", "", ""), ("accept", "pin", "", ""), ("pin", "write", "", "down"), ("write", "pr", "", "down"), ("pr", "ci", "", ""), ("ci", "merge", "", "")])
    draw(out, "two-shortcuts", "The two shortcuts", [("Small correction", "grey"), ("Work asked of a session", "blue")], {
        "fix": (0, 0, "C", "Open a PR", ["With no issue"]),
        "ci": (0, 1, "M", "Approve the CI run", ["Read the code first"]),
        "merge": (0, 2, "M", "Merge", ["No format version changes"]),
        "ask": (1, 0, "M", "Ask for the change", ["With no issue and no PR"]),
        "commit": (1, 1, "M", "The session commits to main", ["On its computer, after the tests"]),
        "push": (1, 2, "M", "Approve the push", []),
        "pin": (1, 3, "M", "The programs move their pins", []),
    }, [(a, b, "", "") for a, b in (("fix", "ci"), ("ci", "merge"), ("ask", "commit"), ("commit", "push"), ("push", "pin"))])


if __name__ == "__main__":
    main()

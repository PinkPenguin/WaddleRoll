"""
modules/diablo2/editor.py

Wires the generic EditableTableDialog to a Diablo II ruleset's data
shape: classes (name, excluded, + nested skills). The same editor serves
every ruleset -- the caller passes which one it's editing so the dialog
title says so, since "Manage Classes" alone would be ambiguous once
several rulesets with different class lists exist.
"""

from ui.editable_table import EditableTableDialog


def open_classes_editor(parent, classes: list[dict], ruleset_name: str | None = None):
    def edit_skills(class_row: dict):
        skill_columns = [
            ("name", "Skill", "text"),
            ("excluded", "Excluded", "bool"),
        ]
        skill_dlg = EditableTableDialog(
            f"Skills — {class_row.get('name', '(unnamed class)')}",
            skill_columns,
            class_row.get("skills", []),
            parent=parent,
        )
        if skill_dlg.exec():
            class_row["skills"] = skill_dlg.get_result()

    columns = [
        ("name", "Class", "text"),
        ("excluded", "Excluded", "bool"),
    ]
    title = f"Manage Classes — {ruleset_name}" if ruleset_name else "Manage Classes"
    dlg = EditableTableDialog(
        title, columns, classes,
        extra_action=("Edit Skills...", edit_skills),
        extra_row_defaults={"skills": list},
        parent=parent,
    )
    if dlg.exec():
        return dlg.get_result()
    return None
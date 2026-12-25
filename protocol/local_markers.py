"""Exact v1 marker scripts. Transaction shape is checked during transition."""

CREATE_DATA = "504f43502a01"
BURN_DATA = "504f43502101"
SCRIPTS = {"6a06" + CREATE_DATA: "create", "6a06" + BURN_DATA: "burn"}


def operation_for_scripts(scripts):
    matches = [SCRIPTS[script] for script in scripts if script in SCRIPTS]
    if not matches:
        return None
    if sum(script.startswith("6a") for script in scripts) != 1 or scripts[-1] not in SCRIPTS:
        return "ambiguous-marker"
    return matches[0]

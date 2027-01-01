"""Create/check the frozen compatibility surface against an installed package.

Uses inspect without evaluating annotations or loading optional third-party
libraries. The baseline is captured from the reviewed 0.2.0 and 0.3.0b1
released source trees. New public names are permitted, removals or signature
changes other than appended optional keyword-only parameters require a reviewed compatibility policy revision.
"""
from importlib import import_module
from inspect import Parameter, isclass, isfunction, signature
import json
from pathlib import Path

MODULES = ("address", "bps", "clean", "currency", "datasets", "dates", "geo",
           "holidays", "pandas", "phone", "privacy", "reference", "region",
           "research", "table", "text", "validation")


def _shape(obj):
    return [[p.name, p.kind.name, None if p.default is Parameter.empty else repr(p.default)]
            for p in signature(obj).parameters.values()]


def capture():
    root = import_module("indodatakit")
    result = {"root_exports": sorted(root.__all__), "rules": {}, "callables": {}, "cli": {}}
    for module_name in MODULES:
        try:
            module = import_module(f"indodatakit.{module_name}")
        except ModuleNotFoundError as exc:
            if exc.name == f"indodatakit.{module_name}":
                continue
            raise
        for name, obj in vars(module).items():
            if name.startswith("_"):
                continue
            defined = getattr(obj, "__module__", None) == module.__name__
            if isfunction(obj) and (defined or module_name == "clean" and name in module.RULES):
                result["callables"][f"{module_name}.{name}"] = _shape(obj)
            elif isclass(obj) and defined:
                result["callables"][f"{module_name}.{name}"] = _shape(obj)
                for member, value in vars(obj).items():
                    if not member.startswith("_") and isfunction(value):
                        result["callables"][f"{module_name}.{name}.{member}"] = _shape(value)
        if module_name == "clean":
            result["rules"] = {name: _shape(func) for name, func in module.RULES.items()}
        if module_name == "research":
            result["research_methods"] = list(module.METHODS)
    parser = import_module("indodatakit.cli")._parser()
    # argparse's subparser action exposes the CLI command/flag contract.
    for action in parser._actions:
        if hasattr(action, "choices") and isinstance(action.choices, dict):
            for command, subparser in action.choices.items():
                result["cli"][command] = {
                    a.dest: {"flags": a.option_strings, "required": a.required,
                             "nargs": a.nargs, "default": repr(a.default),
                             "choices": list(a.choices) if a.choices is not None else None}
                    for a in subparser._actions if a.dest != "help"
                }
    return result


def assert_compatible(baseline, current):
    for name in baseline["root_exports"]:
        if name not in current["root_exports"]:
            raise AssertionError(f"Removed public export: {name}")
    for key in ("rules", "callables"):
        for name, spec in baseline[key].items():
            actual = current[key].get(name)
            # Only optional keyword-only parameters appended after the
            # complete released signature are backward compatible.
            additive = (key == "callables" and actual is not None
                        and actual[:len(spec)] == spec
                        and all(p[1] == "KEYWORD_ONLY" and p[2] is not None
                                for p in actual[len(spec):]))
            if actual != spec and not additive:
                raise AssertionError(f"Changed {key} signature: {name}")
    for name, command in baseline["cli"].items():
        for arg, spec in command.items():
            if current["cli"].get(name, {}).get(arg) != spec:
                raise AssertionError(f"Changed CLI argument: {name}.{arg}")
    for method in baseline.get("research_methods", []):
        if method not in current.get("research_methods", []):
            raise AssertionError(f"Removed research method: {method}")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", action="store_true")
    args = parser.parse_args()
    if args.capture:
        print(json.dumps(capture(), ensure_ascii=False, sort_keys=True, indent=2))
    else:
        current = capture()
        for path in sorted((Path(__file__).resolve().parents[1] / "tests" / "contracts").glob("*.json")):
            baseline = json.loads(path.read_text(encoding="utf-8"))
            assert_compatible(baseline, current)
            print(f"{path.stem}: {len(baseline['callables'])} callables, {len(baseline['rules'])} rules, {len(baseline['cli'])} CLI commands compatible")

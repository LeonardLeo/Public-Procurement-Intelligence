"""Opt-in local Draft 4 validation. No remote reference retrieval."""
from urllib.parse import unquote


def _schema_nodes(schema):
    """Yield JSON pointer paths only for actual Draft 4 schema positions."""
    stack = [("", schema)]
    while stack:
        path, node = stack.pop()
        yield path, node
        for key in ("properties", "patternProperties", "definitions", "dependencies"):
            for name, child in node.get(key, {}).items():
                if isinstance(child, dict):
                    escaped = name.replace("~", "~0").replace("/", "~1")
                    stack.append((f"{path}/{key}/{escaped}", child))
        for key in ("additionalProperties", "additionalItems", "not", "items"):
            if isinstance(node.get(key), dict):
                stack.append((f"{path}/{key}", node[key]))
        for key in ("allOf", "anyOf", "oneOf", "items"):
            if isinstance(node.get(key), list):
                stack.extend((f"{path}/{key}/{i}", child) for i, child in enumerate(node[key]))


def validate_compiled(record, schema):
    from jsonschema import Draft4Validator, FormatChecker
    from referencing import Registry
    checker = FormatChecker()
    try:
        Draft4Validator.check_schema(schema)
    except Exception as exc:
        raise ValueError("Invalid local Draft 4 schema") from exc
    nodes = dict(_schema_nodes(schema))
    for node in nodes.values():
        if "format" in node and node["format"] not in checker.checkers:
            raise ValueError("Unsupported schema format; install format dependencies")
        if "$ref" in node:
            ref = node["$ref"]
            if not isinstance(ref, str) or not ref.startswith("#/") or unquote(ref[1:]) not in nodes:
                raise ValueError("Nonlocal or non-schema reference")
        if "$schema" in node and node["$schema"] not in ("http://json-schema.org/draft-04/schema#", "http://json-schema.org/draft-04/schema"):
            raise ValueError("Unsupported schema dialect")
    try:
        validator = Draft4Validator(schema, format_checker=checker, registry=Registry())
        error = next(validator.iter_errors(record), None)
    except Exception as exc:
        raise ValueError("Local schema validation unavailable") from exc
    if error is not None:
        raise ValueError("Compiled record fails supplied schema")

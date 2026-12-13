"""Opt-in local Draft 4 validation. No remote reference retrieval."""
def validate_compiled(record,schema):
    from jsonschema import Draft4Validator,FormatChecker
    from referencing import Registry
    checker=FormatChecker()
    stack=[schema]
    while stack:
        node=stack.pop()
        if isinstance(node,dict):
            if "format" in node and node["format"] not in checker.checkers:
                raise ValueError("Unsupported schema format; install format dependencies")
            if "$ref" in node and (not isinstance(node["$ref"],str) or not node["$ref"].startswith("#/")):
                raise ValueError("Nonlocal schema reference")
            stack.extend(node.values())
        elif isinstance(node,list):stack.extend(node)
    try:
        Draft4Validator.check_schema(schema)
        validator=Draft4Validator(schema,format_checker=checker,registry=Registry())
        error=next(validator.iter_errors(record),None)
    except Exception as exc:
        raise ValueError("Local schema validation unavailable") from exc
    if error is not None:raise ValueError("Compiled record fails supplied schema")

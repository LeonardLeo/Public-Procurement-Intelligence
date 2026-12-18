"""Opt-in local Draft 4 validation. No remote reference retrieval."""
def validate_compiled(record,schema):
    from jsonschema import Draft4Validator,FormatChecker
    from referencing import Registry
    checker=FormatChecker()
    Draft4Validator.check_schema(schema)
    stack=[schema]
    while stack:
        node=stack.pop()
        if not isinstance(node,dict):
            raise ValueError("Expected schema object")
        if "format" in node and (not isinstance(node["format"],str) or node["format"] not in checker.checkers):
            raise ValueError("Unsupported schema format; install format dependencies")
        if "$ref" in node and (not isinstance(node["$ref"],str) or not node["$ref"].startswith("#/")):
            raise ValueError("Nonlocal schema reference")
        for key in ("properties","patternProperties","definitions"):
            stack.extend(node.get(key,{}).values())
        for key in ("additionalProperties","additionalItems","not"):
            if isinstance(node.get(key),dict):stack.append(node[key])
        for key in ("allOf","anyOf","oneOf"):
            stack.extend(node.get(key,[]))
        items=node.get("items")
        if isinstance(items,dict):stack.append(items)
        elif isinstance(items,list):stack.extend(items)
        stack.extend(v for v in node.get("dependencies",{}).values() if isinstance(v,dict))
    try:
        validator=Draft4Validator(schema,format_checker=checker,registry=Registry())
        error=next(validator.iter_errors(record),None)
    except Exception as exc:
        raise ValueError("Local schema validation unavailable") from exc
    if error is not None:raise ValueError("Compiled record fails supplied schema")

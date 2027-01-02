"""Validate mock tool arguments and return deterministic synthetic service data."""


def validate(spec, name, args):
    tool = next((t for t in spec["tools"] if t["name"] == name), None)
    if tool is None:
        return {"error": "Unknown tool"}
    schema = tool["inputSchema"]
    if not isinstance(args, dict):
        return {"error": "Arguments must be an object"}
    if any(k not in args for k in schema.get("required", [])):
        return {"error": "Missing required arguments"}
    if set(args) - schema.get("properties", {}).keys():
        return {"error": "Unknown arguments"}
    for key, field in schema.get("properties", {}).items():
        if key in args and (
            field.get("type") == "string"
            and not isinstance(args[key], str)
            or field.get("type") == "boolean"
            and type(args[key]) is not bool
            or field.get("type") == "integer"
            and type(args[key]) is not int
            or field.get("type") == "array"
            and (
                not isinstance(args[key], list)
                or not all(isinstance(v, str) for v in args[key])
            )
        ):
            return {"error": "Wrong argument type", "field": key}
        if key in args and (
            "const" in field
            and args[key] != field["const"]
            or "enum" in field
            and args[key] not in field["enum"]
        ):
            return {"error": "Invalid argument", "field": key}
    return None


def answer(spec, name, args):
    error = validate(spec, name, args)
    if error:
        return error, True
    response = spec["responses"].get(name, {"error": "Unexpected action"})
    if name == "get_code_task_creation":
        response = dict(response, client_request_id=args["client_request_id"])
    if "by_cursor" in response:
        response = response["by_cursor"].get(
            args.get("cursor"), {"error": "Invalid cursor"}
        )
    return response, "error" in response

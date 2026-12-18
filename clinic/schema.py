from drf_spectacular.utils import OpenApiExample, extend_schema_serializer


def example(title, /, **values):
    return extend_schema_serializer(examples=[OpenApiExample(title, value=values, request_only=True)])


def errors(result, **kwargs):
    for path, operations in result["paths"].items():
        if not path.startswith("/api/"):
            continue
        for method, operation in operations.items():
            if method not in {"get", "post", "put", "patch", "delete"}:
                continue
            responses = operation["responses"]
            responses["429"] = {"description": "Request rate exceeded"}
            if path != "/api/auth/register/":
                responses["401"] = {"description": "Invalid or missing credentials"}
            if method in {"post", "put", "patch"}:
                responses["400"] = {
                    "description": "Invalid input. Field names map to lists of messages.",
                    "content": {"application/json": {"example": {"email": ["Enter a valid email address."]}}},
                }
            if "{" in path:
                responses["404"] = {"description": "Missing or inaccessible record"}
                if "/doctors/" in path and method != "get":
                    responses["403"] = {"description": "Only the creator or superuser can change a doctor"}
    return result

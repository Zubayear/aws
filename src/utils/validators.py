# src/utils/validators.py

VALID_STATUSES = ['todo', 'in_progress', 'done']
VALID_PRIORITIES = ['low', 'medium', 'high']


def validate_create_task(body: dict) -> tuple[bool, str]:
    """Validate task creation payload."""
    required_fields = ['user_id', 'title']

    for field in required_fields:
        if field not in body or not body[field].strip():
            return False, f"'{field}' is required"

    if 'status' in body and body['status'] not in VALID_STATUSES:
        return False, f"Invalid status. Must be one of: {VALID_STATUSES}"

    if 'priority' in body and body['priority'] not in VALID_PRIORITIES:
        return False, f"Invalid priority. Must be one of: {VALID_PRIORITIES}"

    return True, ""


def validate_update_task(body: dict) -> tuple[bool, str]:
    """Validate task update payload."""
    if not body:
        return False, "Request body cannot be empty"

    allowed_fields = ['title', 'description', 'status', 'priority', 'due_date']
    for field in body:
        if field not in allowed_fields:
            return False, f"Cannot update field: '{field}'"

    if 'status' in body and body['status'] not in VALID_STATUSES:
        return False, f"Invalid status. Must be one of: {VALID_STATUSES}"

    if 'priority' in body and body['priority'] not in VALID_PRIORITIES:
        return False, f"Invalid priority. Must be one of: {VALID_PRIORITIES}"

    return True, ""
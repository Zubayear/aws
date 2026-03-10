# src/update_task.py
from decimal import Decimal
import json
from datetime import datetime, timezone
import os

import boto3

dynamodb = boto3.resource('dynamodb')

def handler(event, context):
    """
    PUT /tasks/{task_id}
    Body: { user_id, title?, description?, status?, priority?, due_date? }
    """
    try:
        # 1. Parse inputs
        path_params = event.get('pathParameters', {}) or {}
        task_id = path_params.get('task_id')
        body = json.loads(event.get('body', '{}'))

        user_id = body.pop('user_id', None)
        if not task_id or not user_id:
            return error("'task_id' in path and 'user_id' in body are required", 400)

        # 2. Validate update fields
        is_valid, msg = validate_update_task(body)
        if not is_valid:
            return error(msg, 400)

        # 3. Build dynamic update expression
        body['updated_at'] = datetime.now(timezone.utc).isoformat()

        update_parts = []
        expression_values = {}
        expression_names = {}

        for i, (key, value) in enumerate(body.items()):
            attr_name = f"#attr{i}"
            attr_val = f":val{i}"
            update_parts.append(f"{attr_name} = {attr_val}")
            expression_names[attr_name] = key
            expression_values[attr_val] = value

        update_expression = "SET " + ", ".join(update_parts)

        # 4. Update in DynamoDB
        table = dynamodb.Table(os.environ['TABLE_NAME'])
        response = table.update_item(
            Key={
                'PK': f"USER#{user_id}",
                'SK': f"TASK#{task_id}"
            },
            UpdateExpression=update_expression,
            ExpressionAttributeNames=expression_names,
            ExpressionAttributeValues=expression_values,
            ConditionExpression="attribute_exists(PK)",   # ensure item exists
            ReturnValues='ALL_NEW'
        )

        # 5. Return updated item
        item = response['Attributes']
        data = {k: v for k, v in item.items() if k not in ('PK', 'SK')}
        return success(data)

    except json.JSONDecodeError:
        return error("Invalid JSON in request body", 400)
    except table.meta.client.exceptions.ConditionalCheckFailedException:
        return error("Task not found", 404)
    except Exception as e:
        print(f"Error: {str(e)}")
        return error("Internal server error", 500)

VALID_STATUSES = ['todo', 'in_progress', 'done']
VALID_PRIORITIES = ['low', 'medium', 'high'] 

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


class DecimalEncoder(json.JSONEncoder):
    """Handle Decimal types from DynamoDB."""
    def default(self, obj):
        if isinstance(obj, Decimal):
            if obj % 1 == 0:
                return int(obj)
            return float(obj)
        return super().default(obj)


def api_response(status_code: int, body: dict) -> dict:
    """Build a standard API Gateway response."""
    return {
        'statusCode': status_code,
        'headers': {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': '*',           # CORS
            'Access-Control-Allow-Methods': 'GET,POST,PUT,DELETE,OPTIONS',
            'Access-Control-Allow-Headers': 'Content-Type'
        },
        'body': json.dumps(body, cls=DecimalEncoder)
    }


def success(data, status_code=200):
    return api_response(status_code, {'success': True, 'data': data})


def error(message, status_code=400):
    return api_response(status_code, {'success': False, 'error': message})
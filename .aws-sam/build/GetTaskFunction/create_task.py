from decimal import Decimal
import json
import os
import uuid
import boto3
from datetime import datetime, timezone


dynamodb = boto3.resource('dynamodb')

def handler(event, context):
    try:
        body = json.loads(event.get('body', '{}'))
        is_valid, msg = validate_create_task(body)
        if not is_valid:
            return error(msg, 400)
        
        task_id = str(uuid.uuid4())[:8]
        user_id = body['user_id']
        now = datetime.now(timezone.utc).isoformat()

        item = {
            # Keys (Single Table Design)
            'PK': f"USER#{user_id}",
            'SK': f"TASK#{task_id}",

            # Attributes
            'task_id': task_id,
            'user_id': user_id,
            'title': body['title'],
            'description': body.get('description', ''),
            'status': body.get('status', 'todo'),
            'priority': body.get('priority', 'medium'),
            'due_date': body.get('due_date', ''),
            'created_at': now,
            'updated_at': now
        }

        table = dynamodb.Table(os.environ['TABLE_NAME'])
        table.put_item(Item=item)
        
        response_date = {k: v for k, v in item.items() if k not in ('PK', 'SK')}
        return success(response_date, status_code=201)
    except json.JSONDecodeError:
        return error("Invalid JSON in request body", 400)
    except Exception as e:
        print(f"Error: {str(e)}")
        return error("Internal server error", 500)
    
    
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
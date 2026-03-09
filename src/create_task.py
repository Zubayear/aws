import json
import uuid
from datetime import datetime, timezone

from utils.db import get_table
from utils.response import success, error
from utils.validators import validate_create_task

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

        table = get_table()
        table.put_item(Item=item)
        
        response_date = {k: v for k, v in item.items() if k not in ('PK', 'SK')}
        return success(response_date, status_code=201)
    except json.JSONDecodeError:
        return error("Invalid JSON in request body", 400)
    except Exception as e:
        print(f"Error: {str(e)}")
        return error("Internal server error", 500)
    
    

# src/update_task.py
import json
from datetime import datetime, timezone

from utils.db import get_table
from utils.response import success, error
from utils.validators import validate_update_task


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
        table = get_table()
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
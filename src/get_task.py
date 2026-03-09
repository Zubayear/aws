# src/get_task.py
from utils.db import get_table
from utils.response import success, error


def handler(event, context):
    """
    GET /tasks/{task_id}?user_id=xxx
    """
    try:
        # 1. Get parameters
        path_params = event.get('pathParameters', {}) or {}
        query_params = event.get('queryStringParameters', {}) or {}

        task_id = path_params.get('task_id')
        user_id = query_params.get('user_id')

        if not task_id or not user_id:
            return error("Both 'task_id' (path) and 'user_id' (query) are required", 400)

        # 2. Fetch from DynamoDB
        table = get_table()
        response = table.get_item(
            Key={
                'PK': f"USER#{user_id}",
                'SK': f"TASK#{task_id}"
            }
        )

        # 3. Check if found
        item = response.get('Item')
        if not item:
            return error("Task not found", 404)

        # 4. Return clean response
        data = {k: v for k, v in item.items() if k not in ('PK', 'SK')}
        return success(data)

    except Exception as e:
        print(f"Error: {str(e)}")
        return error("Internal server error", 500)
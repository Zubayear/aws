# src/delete_task.py
from utils.db import get_table
from utils.response import success, error


def handler(event, context):
    """
    DELETE /tasks/{task_id}?user_id=xxx
    """
    try:
        # 1. Get parameters
        path_params = event.get('pathParameters', {}) or {}
        query_params = event.get('queryStringParameters', {}) or {}

        task_id = path_params.get('task_id')
        user_id = query_params.get('user_id')

        if not task_id or not user_id:
            return error("Both 'task_id' and 'user_id' are required", 400)

        # 2. Delete from DynamoDB
        table = get_table()
        response = table.delete_item(
            Key={
                'PK': f"USER#{user_id}",
                'SK': f"TASK#{task_id}"
            },
            ConditionExpression="attribute_exists(PK)",
            ReturnValues='ALL_OLD'        # Return deleted item
        )

        deleted_item = response.get('Attributes')
        if not deleted_item:
            return error("Task not found", 404)

        return success({
            'message': 'Task deleted successfully',
            'task_id': task_id
        })

    except table.meta.client.exceptions.ConditionalCheckFailedException:
        return error("Task not found", 404)
    except Exception as e:
        print(f"Error: {str(e)}")
        return error("Internal server error", 500)
# src/list_tasks.py
from boto3.dynamodb.conditions import Key, Attr
from utils.db import get_table
from utils.response import success, error


def handler(event, context):
    """
    GET /tasks?user_id=xxx&status=todo&limit=20
    """
    try:
        # 1. Get query parameters
        params = event.get('queryStringParameters', {}) or {}
        user_id = params.get('user_id')

        if not user_id:
            return error("'user_id' query parameter is required", 400)

        status_filter = params.get('status')
        limit = int(params.get('limit', 50))

        table = get_table()

        # 2. Query by status (use GSI) or by user (use main table)
        if status_filter:
            # Use the GSI to query by user_id + status
            response = table.query(
                IndexName='StatusIndex',
                KeyConditionExpression=(
                    Key('user_id').eq(user_id) &
                    Key('status').eq(status_filter)
                ),
                Limit=limit
            )
        else:
            # Query all tasks for a user from main table
            response = table.query(
                KeyConditionExpression=(
                    Key('PK').eq(f"USER#{user_id}") &
                    Key('SK').begins_with("TASK#")
                ),
                Limit=limit,
                ScanIndexForward=False     # newest first
            )

        # 3. Clean up response
        items = [
            {k: v for k, v in item.items() if k not in ('PK', 'SK')}
            for item in response['Items']
        ]

        return success({
            'tasks': items,
            'count': len(items),
            'user_id': user_id
        })

    except Exception as e:
        print(f"Error: {str(e)}")
        return error("Internal server error", 500)
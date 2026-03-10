# src/get_task.py
from decimal import Decimal
import json
import os

import boto3

dynamodb = boto3.resource('dynamodb')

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
        table = dynamodb.Table(os.environ['TABLE_NAME'])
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
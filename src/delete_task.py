# src/delete_task.py
from decimal import Decimal
import json
import os

import boto3

dynamodb = boto3.resource('dynamodb')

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
        table = dynamodb.Table(os.environ['TABLE_NAME'])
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
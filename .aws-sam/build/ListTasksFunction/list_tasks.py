# src/list_tasks.py
from decimal import Decimal
import json
import os

from boto3.dynamodb.conditions import Key, Attr
import boto3

dynamodb = boto3.resource('dynamodb')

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

        table = dynamodb.Table(os.environ['TABLE_NAME'])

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
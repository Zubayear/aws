# src/utils/response.py
import json
from decimal import Decimal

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
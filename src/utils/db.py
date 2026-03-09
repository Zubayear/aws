import boto3
import os

def get_table():
    dynamodb = boto3.resource('dynamodb')
    table_name = os.environ.get('TABLE_NAME', 'Tasks')
    return dynamodb.Table(table_name)
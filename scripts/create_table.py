import boto3
import sys

def create_table(table_name):
  table = dynamodb.create_table(
    TableName=table_name,
    KeySchema=[
      {
        'AttributeName': 'user_id',
        'KeyType': 'HASH'
      }
    ],
    AttributeDefinitions=[
      {
        'AttributeName': 'user_id',
        'AttributeType': 'S'
      }
    ],
    BillingMode='PAY_PER_REQUEST'
  )

  table.meta.client.get_waiter('table_exists').wait(TableName='Users')
  print(f"✅ Table '{table_name}' created! Status: {table.table_status}")
  return table
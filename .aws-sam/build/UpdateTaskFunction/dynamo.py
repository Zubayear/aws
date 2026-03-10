import boto3
from boto3.dynamodb.conditions import Key, Attr
from botocore.exceptions import ClientError
import json
from decimal import Decimal
import uuid
from datetime import datetime

dynamodb_client = boto3.client('dynamodb')
dynamodb = boto3.resource('dynamodb')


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


def create_orders_table():
  table = dynamodb.create_table(
    TableName='Orders',
    KeySchema=[
      {
        'AttributeName': 'user_id',
        'KeyType': 'HASH'
      },
      {
        'AttributeName': 'order_id',
        'KeyType': 'RANGE'
      }
    ],
    AttributeDefinitions=[
      {'AttributeName': 'user_id', 'AttributeType': 'S'},
      {'AttributeName': 'order_id', 'AttributeType': 'S'},
    ],
    BillingMode='PAY_PER_REQUEST'
  )
  table.meta.client.get_waiter('table_exists').wait(TableName='Orders')
  print(f"✅ Table 'Orders' created!")
  return table


def create_table_with_gsi():
  table = dynamodb.create_table(
    TableName='UsersWithGSI',
    KeySchema=[
      {'AttributeName': 'user_id', 'KeyType': 'HASH'}
    ],
    AttributeDefinitions=[
      {'AttributeName': 'user_id', 'AttributeType': 'S'},
      {'AttributeName': 'email', 'AttributeType': 'S'},
      {'AttributeName': 'city', 'AttributeType': 'S'},
    ],
    GlobalSecondaryIndexes=[
      {
        'IndexName': 'EmailIndex',
        'KeySchema': [
          {'AttributeName': 'email', 'KeyType': 'HASH'}
        ],
        'Projection': {'ProjectionType': 'ALL'},  # ALL, KEYS_ONLY, INCLUDE
      },
      {
        'IndexName': 'CityIndex',
        'KeySchema': [
          {'AttributeName': 'city', 'KeyType': 'HASH'},
          {'AttributeName': 'user_id', 'KeyType': 'RANGE'}
        ],
        'Projection': {'ProjectionType': 'ALL'},
      }
    ],
    BillingMode='PAY_PER_REQUEST'
  )
  table.meta.client.get_waiter('table_exists').wait(TableName='UsersWithGSI')
  print("✅ Table with GSI created!")
  return table


def create_provisioned_table():
  table = dynamodb.create_table(
    TableName='Products',
    KeySchema=[
      {'AttributeName': 'product_id', 'KeyType': 'HASH'}
    ],
    AttributeDefinitions=[
      {'AttributeName': 'product_id', 'AttributeType': 'S'}
    ],
    ProvisionedThroughput={
      'ReadCapacityUnits': 5,
      'WriteCapacityUnits': 5
    }
  )
  table.meta.client.get_waiter('table_exists').wait(TableName='Products')
  print("✅ Provisioned table created!")
  return table


def list_tables():
  tables = dynamodb_client.list_tables()['TableNames']
  print("📋 Your DynamoDB Tables:")
  for t in tables:
    print(f"   📁 {t}")
  return tables


def describe_table(table_name):
  table = dynamodb.Table(table_name)
  print(f"Table: {table.table_name}")
  print(f"Status: {table.table_status}")
  print(f"Item Count: {table.item_count}")
  print(f"Size (bytes): {table.table_size_bytes}")
  print(f"Key Schema: {table.key_schema}")
  print(f"Attribute Definitions: {table.attribute_definitions}")

  if table.global_secondary_indexes:
    print("GSIs:")
    for gsi in table.global_secondary_indexes:
      print(f"  - {gsi['IndexName']}: {gsi['KeySchema']}")


def delete_table(table_name):
  table = dynamodb.Table(table_name)
  table.delete()
  table.meta.client.get_waiter('table_not_exists').wait(TableName=table_name)
  print(f"✅ Table '{table_name}' deleted!")


def put_item():
  table = dynamodb.Table('Users')
  table.put_item(
    Item={
      'user_id': 'U001',
      'name': 'Alice Johnson',
      'email': 'alice@example.com',
      'age': 30,
      'address': {  # Nested Map
        'street': '123 Main St',
        'city': 'New York',
        'state': 'NY'
      },
      'hobbies': ['reading', 'coding'],  # List
      'is_active': True,  # Boolean
      'scores': set([95, 87, 92]),  # Number Set
      'tags': set(['premium', 'verified'])  # String Set
    }
  )
  print("✅ Item created!")


def put_item_if_not_exists(user_id, name, email):
  table = dynamodb.Table('Users')
  try:
    table.put_item(
      Item={
        'user_id': user_id,
        'name': name,
        'email': email
      },
      ConditionExpression='attribute_not_exists(user_id)'
    )
    print(f"✅ User '{user_id}' created!")
  except ClientError as e:
    if e.response['Error']['Code'] == 'ConditionalCheckFailedException':
      print(f"⚠️ User '{user_id}' already exists!")
    else:
      raise


def batch_write_users(users):
  table = dynamodb.Table('Users')
  with table.batch_writer() as batch:
    for user in users:
      batch.put_item(Item=user)
  print(f"✅ {len(users)} users inserted!")


def get_user(user_id):
  """Get a single item by primary key - FASTEST operation"""
  table = dynamodb.Table('Users')
  response = table.get_item(
    Key={'user_id': user_id}
  )

  item = response.get('Item')
  if item:
    print(f"Found: {item}")
  else:
    print("❌ Item not found")
  return item

class TaskManager:
  def __init__(self, table_name='Tasks'):
    self.dynamodb = boto3.resource('dynamodb')
    self.client = boto3.client('dynamodb')
    self.table_name = table_name
    self.table = None

  def create_table(self):
    try:
      self.table = self.dynamodb.create_table(
        TableName=self.table_name,
        KeySchema=[
          {'AttributeName': 'user_id', 'KeyType': 'HASH'},
          {'AttributeName': 'task_id', 'KeyType': 'RANGE'}
        ],
        AttributeDefinitions=[
          {'AttributeName': 'user_id', 'AttributeType': 'S'},
          {'AttributeName': 'task_id', 'AttributeType': 'S'},
          {'AttributeName': 'status', 'AttributeType': 'S'},
          {'AttributeName': 'due_date', 'AttributeType': 'S'}
        ],
        GlobalSecondaryIndexes=[
          {
            'IndexName': 'StatusIndex',
            'KeySchema': [
              {'AttributeName': 'user_id', 'KeyType': 'HASH'},
              {'AttributeName': 'status', 'KeyType': 'RANGE'},
            ],
            'Projection': {'ProjectionType': 'ALL'}
          },
          {
            'IndexName': 'DueDateIndex',
            'KeySchema': [
              {'AttributeName': 'user_id', 'KeyType': 'HASH'},
              {'AttributeName': 'due_date', 'KeyType': 'RANGE'},
            ],
            'Projection': {'ProjectionType': 'ALL'}
          }
        ],
        BillingMode='PAY_PER_REQUEST'
      )

      self.table.meta.client.get_waiter('table_exists').wait(TableName=self.table_name)
      print(f"✅ Table '{self.table_name}' created!")

    except ClientError as e:
      if e.response['Error']['Code'] == 'ResourceInUseException':
        self.table = self.dynamodb.Table(self.table_name)
        print(f"📋 Table '{self.table_name}' already exists.")
      else:
        raise

  def add_task(self, user_id, title, description='', priority='medium', due_date=None, tags=None):
    task_id = f'TASK-{uuid.uuid4().hex[:8].upper()}'
    now = datetime.now().isoformat()

    item = {
      'user_id': user_id,
      'task_id': task_id,
      'title': title,
      'description': description,
      'status': 'todo',
      'priority': priority,
      'created_at': now,
      'updated_at': now
    }

    if due_date:
      item['due_date'] = due_date
    if tags:
      item['tags'] = set(tags)

    self.table.put_item(Item=item)
    print(f"✅ Task created: {task_id} - '{title}'")
    return task_id
  
  def get_task(self, user_id, task_id):
    response = self.table.get_item(
      Key={'user_id': user_id, 'task_id': task_id}
    )
    return response.get('Item')
  
  def get_all_tasks(self, user_id):
    response = self.table.query(
      KeyConditionExpression=Key('user_id').eq(user_id)
    )
    return response['Items']
  
  def get_tasks_by_status(self, user_id, status):
    response = self.table.query(
      IndexName='StatusIndex',
      KeyConditionExpression=(
        Key('user_id').eq(user_id) &
        Key('status').eq(status)
      )
    )
    return response['Items']
  
  def get_upcoming_tasks(self, user_id, before_date):
    response = self.table.query(
      IndexName='DueDateIndex',
      KeyConditionExpression=(
        Key('user_id').eq(user_id) &
        Key('due_date').lte(before_date)
      ),
      FilterExpression=Attr('status').ne('done')
    )
    return response['Items']
  
  def search_tasks(self, user_id, keyword):
    response = self.table.query(
      KeyConditionExpression=Key('user_id').eq(user_id),
      FilterExpression=(
        Attr('title').contains(keyword) |
        Attr('description').contains(keyword)
      )
    )
    return response['Items']
  
  def update_status(self, user_id, task_id, new_status):
    valid = ['todo', 'in_progress', 'done', 'cancelled']
    if new_status not in valid:
      raise ValueError(f'Status must be one of: {valid}')
    
    response = self.table.update_item(
      Key={'user_id': user_id, 'task_id': task_id},
      UpdateExpression='SET #s = :status, updated_at = :now',
      ExpressionAttributeNames={'#s': 'status'},
      ExpressionAttributeValues={
        ':status': new_status,
        ':now': datetime.now().isoformat()
      },
      ConditionExpression='attribute_exists(task_id)',
      ReturnValues='ALL_NEW'
    )
    print(f"✅ Task {task_id} → {new_status}")
    return response['Attributes']
  
  def update_task(self, user_id, task_id, **kwargs):
        """Update any task attributes"""
        update_parts = []
        attr_values = {}
        attr_names = {}

        for key, value in kwargs.items():
            placeholder = f':val_{key}'
            name_placeholder = f'#attr_{key}'
            update_parts.append(f'{name_placeholder} = {placeholder}')
            attr_values[placeholder] = value
            attr_names[name_placeholder] = key

        # Always update timestamp
        update_parts.append('updated_at = :now')
        attr_values[':now'] = datetime.now().isoformat()

        self.table.update_item(
            Key={'user_id': user_id, 'task_id': task_id},
            UpdateExpression='SET ' + ', '.join(update_parts),
            ExpressionAttributeValues=attr_values,
            ExpressionAttributeNames=attr_names
        )
        print(f"✅ Task {task_id} updated!")

  # ===== DELETE =====
  def delete_task(self, user_id, task_id):
      """Delete a task"""
      self.table.delete_item(
          Key={'user_id': user_id, 'task_id': task_id}
      )
      print(f"✅ Task {task_id} deleted!")

  def delete_completed_tasks(self, user_id):
      """Delete all completed tasks for a user"""
      tasks = self.get_tasks_by_status(user_id, 'done')
      with self.table.batch_writer() as batch:
          for task in tasks:
              batch.delete_item(Key={
                  'user_id': task['user_id'],
                  'task_id': task['task_id']
              })
      print(f"✅ Deleted {len(tasks)} completed tasks")

  # ===== STATS =====
  def get_stats(self, user_id):
      """Get task statistics"""
      tasks = self.get_all_tasks(user_id)
      stats = {
          'total': len(tasks),
          'todo': 0, 'in_progress': 0, 'done': 0, 'cancelled': 0
      }
      for t in tasks:
          status = t.get('status', 'todo')
          stats[status] = stats.get(status, 0) + 1

      print(f"\n📊 Stats for {user_id}:")
      print(f"   Total: {stats['total']}")
      print(f"   Todo: {stats['todo']}")
      print(f"   In Progress: {stats['in_progress']}")
      print(f"   Done: {stats['done']}")
      return stats

  # ===== DISPLAY =====
  def display_tasks(self, tasks):
      if not tasks:
          print("   No tasks found.")
          return
      for t in tasks:
          status_icons = {
              'todo': '⬜', 'in_progress': '🔶',
              'done': '✅', 'cancelled': '❌'
          }
          icon = status_icons.get(t.get('status'), '❓')
          due = t.get('due_date', 'No due date')
          print(f"   {icon} [{t['task_id']}] {t['title']} "
                f"(Priority: {t.get('priority', '-')}, Due: {due})")

if __name__ == '__main__':
  # create_table('Users')
  tables = list_tables()
  # for t in tables:
      # describe_table(t)

  for t in tables:
    delete_table(t)
  # put_item()
  # put_item_if_not_exists('U001', 'Alice', 'alice@email.com')
  # users = [
  #     {'user_id': 'U001', 'name': 'Alice',   'email': 'alice@e.com',   'age': 30, 'city': 'NYC'},
  #     {'user_id': 'U002', 'name': 'Bob',     'email': 'bob@e.com',     'age': 25, 'city': 'LA'},
  #     {'user_id': 'U003', 'name': 'Charlie', 'email': 'charlie@e.com', 'age': 35, 'city': 'NYC'},
  #     {'user_id': 'U004', 'name': 'Diana',   'email': 'diana@e.com',   'age': 28, 'city': 'Chicago'},
  #     {'user_id': 'U005', 'name': 'Eve',     'email': 'eve@e.com',     'age': 32, 'city': 'NYC'},
  # ]
  # batch_write_users(users)
  # user = get_user('U001')
  # create_orders_table()
  # create_provisioned_table()
  # create_table_with_gsi()

  # tm = TaskManager()
  # tm.create_table()

  # USER = 'user_alice'

  # # Create tasks
  # t1 = tm.add_task(USER, 'Build REST API',
  #                   description='Create endpoints for task manager',
  #                   priority='high', due_date='2024-12-15',
  #                   tags=['backend', 'python'])

  # t2 = tm.add_task(USER, 'Write unit tests',
  #                   priority='medium', due_date='2024-12-20',
  #                   tags=['testing'])

  # t3 = tm.add_task(USER, 'Deploy to AWS',
  #                   priority='high', due_date='2024-12-25',
  #                   tags=['devops', 'aws'])

  # t4 = tm.add_task(USER, 'Buy groceries',
  #                   priority='low', due_date='2024-12-10')

  # # List all tasks
  # print("\n📋 All Tasks:")
  # all_tasks = tm.get_all_tasks(USER)
  # tm.display_tasks(all_tasks)

  # # Update status
  # tm.update_status(USER, t1, 'in_progress')
  # tm.update_status(USER, t4, 'done')

  # # Update task details
  # tm.update_task(USER, t2, priority='high', description='Add pytest coverage')

  # # Query by status
  # print("\n🔶 In Progress:")
  # tm.display_tasks(tm.get_tasks_by_status(USER, 'in_progress'))

  # # Search
  # print("\n🔍 Search 'AWS':")
  # tm.display_tasks(tm.search_tasks(USER, 'AWS'))

  # # Upcoming tasks
  # print("\n⏰ Due before 2024-12-20:")
  # tm.display_tasks(tm.get_upcoming_tasks(USER, '2024-12-20'))

  # # Stats
  # tm.get_stats(USER)

  # # Cleanup
  # tm.delete_completed_tasks(USER)

import json

import boto3
import os
import requests

s3_client = boto3.client('s3')
s3_resource = boto3.resource('s3')

def create_bucket(bucket_name, region='us-east-1'):
    try:
        if region == 'us-east-1':
            s3_client.create_bucket(Bucket=bucket_name)
        else:
            s3_client.create_bucket(
                Bucket=bucket_name,
                CreateBucketConfiguration={
                    'LocationConstraint': region
                }
            )
        print(f"✅ Bucket '{bucket_name}' created successfully!")
    except Exception as e:
        print(f"❌ Error: {e}")

def list_buckets():
    respose = s3_client.list_buckets()
    print('Your S3 Buckets:')
    print('-' * 40)
    res = []
    for bucket in respose['Buckets']:
        print(f"  📁 {bucket['Name']} (Created: {bucket['CreationDate']})")
        res.append(bucket['Name'])
    return res
    
def delete_bucket(bucket_name):
    try:
        s3_client.delete_bucket(Bucket=bucket_name)
        print(f"✅ Bucket '{bucket_name}' deleted!")
    except Exception as e:
        print(f"❌ Error: {e}")

def bucket_exists(bucket_name):
    try:
        s3_client.head_bucket(Bucket=bucket_name)
        return True
    except:
        return False

def upload_file(file_path, bucket_name, object_name=None):
    if object_name is None:
        object_name = file_path
    try:
        s3_client.upload_file(file_path, bucket_name, object_name)
        print(f"✅ '{file_path}' uploaded to '{bucket_name}/{object_name}'")
    except Exception as e:
        print(f"❌ Error: {e}")

def upload_file_with_metadata(file_path, bucket_name, object_name):
    s3_client.upload_file(
        file_path,
        bucket_name,
        object_name,
        ExtraArgs={
            'ContentType': 'application/pdf',
            'Metadata': {
                'author': 'Zubayear',
                'project': 'demo'
            },
            'ServerSideEncryption': 'AES256',
        }
    )

def download_file(bucket_name, object_name, file_path):
    try:
        s3_client.download_file(bucket_name, object_name, file_path)
        print(f"✅ Downloaded '{object_name}' to '{file_path}'")
    except Exception as e:
        print(f"❌ Error: {e}")

def list_objects(bucket_name, prefix=''):
    response = s3_client.list_objects_v2(
        Bucket=bucket_name,
        Prefix=prefix
    )

    if 'Contents' in response:
        print(f"Objects in '{bucket_name}/{prefix}':")
        print("-" * 60)
        for obj in response['Contents']:
            print(f"  📄 {obj['Key']:40s} | {obj['Size']:>10,} bytes | {obj['LastModified']}")
    else:
        print('No objects found.')
    
def list_all_objects(bucket_name, prefix=''):
    """List ALL objects using pagination"""
    paginator = s3_client.get_paginator('list_objects_v2')
    pages = paginator.paginate(Bucket=bucket_name, Prefix=prefix)

    all_objects = []
    for page in pages:
        if 'Contents' in page:
            for obj in page['Contents']:
                all_objects.append(obj)
                print(f"  📄 {obj['Key']} ({obj['Size']} bytes)")

    print(f"\nTotal: {len(all_objects)} objects")
    return all_objects

def list_folders(bucket_name, prefix=''):
    response = s3_client.list_objects_v2(
        Bucket=bucket_name,
        Prefix=prefix,
        Delimiter='/'
    )

    folders = response.get('CommonPrefixes', [])
    for folder in folders:
        print(f"  📁 {folder['Prefix']}")

def delete_object(bucket_name, object_name):
    s3_client.delete_object(Bucket=bucket_name, Key=object_name)
    print(f"✅ Deleted '{object_name}'")

def delete_mulitple_objects(bucket_name, object_keys):
    objects = [{'Key': key} for key in object_keys]
    try:
        response = s3_client.delete_objects(
            Bucket=bucket_name,
            Delete={'Objects': objects}
        )
        print(f'response {json.dumps(response)}')
        deleted = response.get('Deleted', [])
        
        print(f"✅ Deleted {len(deleted)} objects")
    except Exception as e:
        print(f'error {e}')

def empty_and_delete_bucket(bucket_name):
    bucket = s3_resource.Bucket(bucket_name)
    bucket.objects.all().delete()
    print(f"✅ All objects deleted from '{bucket_name}'")

    bucket.delete()
    print(f"✅ Bucket '{bucket_name}' deleted")

def generate_download_url(bucket_name, object_name, expiration=120):
    url = s3_client.generate_presigned_url(
        'get_object',
        Params={
            'Bucket': bucket_name,
            'Key': object_name
        },
        ExpiresIn=expiration
    )
    return url

def generate_upload_url(bucket_name, object_name, expiration=120):
    url = s3_client.generate_presigned_url(
        'put_object',
        Params={
            'Bucket': bucket_name,
            'Key': object_name
        },
        ExpiresIn=expiration
    )
    return url

def copy_object(source_bucket, source_key, dest_bucket, dest_key):
    copy_source = {'Bucket': source_bucket, 'Key': source_key}
    s3_client.copy_object(
        CopySource=copy_source,
        Bucket=dest_bucket,
        Key=dest_key
    )
    print(f"✅ Copied {source_key} → {dest_bucket}/{dest_key}")

def set_public_read_policy(bucket_name):
    policy = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Sid": "PublicReadGetObject",
                "Effect": "Allow",
                "Principal": "*",
                "Action": "s3:GetObject",
                "Resource": f"arn:aws:s3:::{bucket_name}/*"
            }
        ]
    }
    s3_client.put_bucket_policy(
        Bucket=bucket_name,
        Policy=json.dumps(policy)
    )
    print("✅ Public read policy applied")

def enable_versioning(bucket_name):
    s3_client.put_bucket_versioning(
        Bucket=bucket_name,
        VersioningConfiguration={'Status': 'Enabled'}
    )
    print("✅ Versioning enabled")


class ProgressCallback:
    def __init__(self, filename):
        self._size = os.path.getsize(filename)
        self._seen = 0

    def __call__(self, bytes_amount):
        self._seen += bytes_amount
        percentage = (self._seen / self._size) * 100
        print(f"\r📊 Upload Progress: {percentage:.1f}%", end='')

if __name__ == '__main__':
    # create_bucket('my-unique-bucket-name-01833184068')
    # list_buckets()
    # upload_file_with_metadata('Object Oriented Basics Interview PDF.pdf', 'my-bucket-01833184018', 'docs/report.pdf')
    # for bucket_name in list_buckets():
        # delete_bucket(bucket_name)
    
    # s3_client.upload_file(
        # 'Object Oriented Basics Interview PDF.pdf', 'my-bucket-01833184018', 'Object Oriented Basics Interview PDF.pdf',
        # Callback=ProgressCallback('Object Oriented Basics Interview PDF.pdf')
    # )
    bucket_name = 'my-learning-bucket-0183318909'

    # data = {
    #     'name': 'Alice',
    #     'age': 30,
    #     'scores': [95, 87, 92]
    # }
    # s3_client.put_object(
    #     Bucket=bucket_name,
    #     Key='data/user.json',
    #     Body=json.dumps(data),
    #     ContentType='application/json'
    # )

    # with open('myfile.txt', 'rb') as f:
        # s3_client.upload_fileobj(f, bucket_name, 'data/myfile.txt')
    
    # download_file(bucket_name, 'myfile.txt', 'data/myfile.txt')

    # list_all_objects(bucket_name, prefix='data/')
    # list_folders(bucket_name)
    delete_object(bucket_name=bucket_name, object_name='uploads/new_file.txt')
    # delete_mulitple_objects(bucket_name, ['data/user.json', 'docs/report.pdf', 'wallpapers/*'])
    # empty_and_delete_bucket(bucket_name=bucket_name)

    # print(generate_download_url(bucket_name, 'documents/life_goal.txt'))

    # upload_url = generate_upload_url(bucket_name, 'uploads/new_file.txt')
    # print(f"🔗 Upload URL: {upload_url}")

    # requests.put(upload_url, data=b'File content here')
    # enable_versioning(bucket_name)
    set_public_read_policy(bucket_name)
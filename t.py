import boto3

s3 = boto3.client('s3', region_name='us-east-1')

try:
    response = s3.list_buckets()
    print("✓ AWS credentials work!")
    print(f"Found {len(response['Buckets'])} buckets:")
    for bucket in response['Buckets']:
        print(f"  - {bucket['Name']}")
except Exception as e:
    print(f"❌ Error: {e}")
import boto3
import json

# Initialize clients
s3 = boto3.client('s3', region_name='us-east-1')
cloudtrail = boto3.client('cloudtrail', region_name='us-east-1')

# Replace with your KMS key ID
KMS_KEY_ID = '78850578382c80eea03743f0f24ec8f6cfa4ede8dbcd460f98911a162b1f9ed1'  # Get this from KMS console
ACCOUNT_ID = '340350203689'
BUCKET_NAME = f'polystudents3-{ACCOUNT_ID}'
BACKUP_BUCKET_NAME = f'polystudents3-{ACCOUNT_ID}-back'

# ============================================
# JSON Policy Files
# ============================================

# s3-policy.json - Initial policy with user access and CloudTrail
s3_policy = {
    "Version": "2012-10-17",
    "Id": "Policy1659229940982",
    "Statement": [
        {
            "Sid": "AuthorUserS3",
            "Effect": "Allow",
            "Principal": {
                "AWS": f"arn:aws:iam::{ACCOUNT_ID}:root"
            },
            "Action": [
                "s3:PutObject",
                "s3:DeleteObject",
                "s3:GetObject",
                "s3:RestoreObject"
            ],
            "Resource": f"arn:aws:s3:::{BUCKET_NAME}/*"
        },
        {
            "Sid": "AWSCloudTrailAclCheck",
            "Effect": "Allow",
            "Principal": {
                "Service": "cloudtrail.amazonaws.com"
            },
            "Action": "s3:GetBucketAcl",
            "Resource": f"arn:aws:s3:::{BUCKET_NAME}"
        },
        {
            "Sid": "AWSCloudTrailWrite",
            "Effect": "Allow",
            "Principal": {
                "Service": "cloudtrail.amazonaws.com"
            },
            "Action": "s3:PutObject",
            "Resource": f"arn:aws:s3:::{BUCKET_NAME}/AWSLogs/{ACCOUNT_ID}/*",
            "Condition": {
                "StringEquals": {
                    "s3:x-amz-acl": "bucket-owner-full-control"
                }
            }
        }
    ]
}

# Save s3-policy.json
with open('s3-policy.json', 'w') as f:
    json.dump(s3_policy, f, indent=2)

print("✓ Created s3-policy.json")

# ============================================
# s3-policy-update.json - Policy with replication support
s3_policy_update = {
    "Version": "2012-10-17",
    "Id": "Policy1659229940982",
    "Statement": [
        {
            "Sid": "AuthorUserS3",
            "Effect": "Allow",
            "Principal": {
                "AWS": f"arn:aws:iam::{ACCOUNT_ID}:root"
            },
            "Action": [
                "s3:PutObject",
                "s3:DeleteObject",
                "s3:GetObject",
                "s3:RestoreObject"
            ],
            "Resource": f"arn:aws:s3:::{BUCKET_NAME}/*"
        },
        {
            "Sid": "AWSCloudTrailAclCheck",
            "Effect": "Allow",
            "Principal": {
                "Service": "cloudtrail.amazonaws.com"
            },
            "Action": "s3:GetBucketAcl",
            "Resource": f"arn:aws:s3:::{BUCKET_NAME}"
        },
        {
            "Sid": "AWSCloudTrailWrite",
            "Effect": "Allow",
            "Principal": {
                "Service": "cloudtrail.amazonaws.com"
            },
            "Action": "s3:PutObject",
            "Resource": f"arn:aws:s3:::{BUCKET_NAME}/AWSLogs/{ACCOUNT_ID}/*",
            "Condition": {
                "StringEquals": {
                    "s3:x-amz-acl": "bucket-owner-full-control"
                }
            }
        },
        {
            "Effect": "Allow",
            "Principal": {
                "Service": "s3.amazonaws.com"
            },
            "Action": [
                "s3:GetReplicationConfiguration",
                "s3:ListBucket"
            ],
            "Resource": f"arn:aws:s3:::{BUCKET_NAME}"
        },
        {
            "Effect": "Allow",
            "Principal": {
                "Service": "s3.amazonaws.com"
            },
            "Action": [
                "s3:GetObjectVersion",
                "s3:GetObjectVersionAcl",
                "s3:GetObjectVersionTagging"
            ],
            "Resource": f"arn:aws:s3:::{BUCKET_NAME}/*"
        }
    ]
}

# Save s3-policy-update.json
with open('s3-policy-update.json', 'w') as f:
    json.dump(s3_policy_update, f, indent=2)

print("✓ Created s3-policy-update.json")

# ============================================
# enable-replica.json - Policy for backup bucket
enable_replica = {
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Principal": {
                "Service": "s3.amazonaws.com"
            },
            "Action": [
                "s3:ReplicateObject",
                "s3:ReplicateDelete",
                "s3:ReplicateTags"
            ],
            "Resource": f"arn:aws:s3:::{BACKUP_BUCKET_NAME}/*"
        }
    ]
}

# Save enable-replica.json
with open('enable-replica.json', 'w') as f:
    json.dump(enable_replica, f, indent=2)

print("✓ Created enable-replica.json")

# ============================================
# s3-replication.json - Replication configuration
# s3-replication.json - Replication configuration
s3_replication = {
    "Role": f"arn:aws:iam::{ACCOUNT_ID}:role/LabRole",
    "Rules": [
        {
            "Status": "Enabled",
            "Priority": 1,
            "DeleteMarkerReplication": {
                "Status": "Disabled"
            },
            "Filter": {},
            "SourceSelectionCriteria": {
                "SseKmsEncryptedObjects": {
                    "Status": "Enabled"
                }
            },
            "Destination": {
                "Bucket": f"arn:aws:s3:::{BACKUP_BUCKET_NAME}",
                "EncryptionConfiguration": {
                    "ReplicaKmsKeyID": f"arn:aws:kms:us-east-1:{ACCOUNT_ID}:key/{KMS_KEY_ID}"
                }
            }
        }
    ]
}

# Save s3-replication.json
with open('s3-replication.json', 'w') as f:
    json.dump(s3_replication, f, indent=2)

print("✓ Created s3-replication.json")

# ============================================
# Functions to create and configure buckets
# ============================================

def create_bucket(bucket_name, location):
    """Create S3 bucket"""
    try:
        if location == 'us-east-1':
            # us-east-1 doesn't need LocationConstraint
            response = s3.create_bucket(
                Bucket=bucket_name,
                ACL='private'
            )
        else:
            response = s3.create_bucket(
                Bucket=bucket_name,
                ACL='private',
                CreateBucketConfiguration={'LocationConstraint': location}
            )
        print(f"✓ Created bucket: {bucket_name}")
        return response
    except Exception as e:
        print(f"Error creating bucket {bucket_name}: {e}")

def put_bucket_encryption(bucket_name, kms_key):
    """Enable KMS encryption on bucket"""
    try:
        response = s3.put_bucket_encryption(
            Bucket=bucket_name,
            ServerSideEncryptionConfiguration={
                'Rules': [
                    {
                        'ApplyServerSideEncryptionByDefault': {
                            'SSEAlgorithm': 'aws:kms',
                            'KMSMasterKeyID': kms_key
                        },
                        'BucketKeyEnabled': True
                    }
                ]
            }
        )
        print(f"✓ Enabled encryption on: {bucket_name}")
        return response
    except Exception as e:
        print(f"Error enabling encryption on {bucket_name}: {e}")

def put_bucket_policy(bucket_name, policy_file):
    """Apply bucket policy from JSON file"""
    try:
        with open(policy_file, 'r', encoding='utf-8') as f:
            policy_str = f.read()
        
        response = s3.put_bucket_policy(
            Bucket=bucket_name,
            Policy=policy_str
        )
        print(f"✓ Applied policy {policy_file} to: {bucket_name}")
        return response
    except Exception as e:
        print(f"Error applying policy to {bucket_name}: {e}")

def put_bucket_versioning(bucket_name):
    """Enable versioning on bucket"""
    try:
        response = s3.put_bucket_versioning(
            Bucket=bucket_name,
            VersioningConfiguration={'Status': 'Enabled'}
        )
        print(f"✓ Enabled versioning on: {bucket_name}")
        return response
    except Exception as e:
        print(f"Error enabling versioning on {bucket_name}: {e}")

def put_bucket_replication(bucket_name, replication_file):
    """Configure replication"""
    try:
        with open(replication_file, 'r', encoding='utf-8') as f:
            replication_config = json.load(f)
        
        response = s3.put_bucket_replication(
            Bucket=bucket_name,
            ReplicationConfiguration=replication_config
        )
        print(f"✓ Applied replication to: {bucket_name}")
        return response
    except Exception as e:
        print(f"Error applying replication to {bucket_name}: {e}")

def create_cloudtrail(trail_name, bucket_name):
    """Create CloudTrail trail"""
    try:
        response = cloudtrail.create_trail(
            Name=trail_name,
            S3BucketName=bucket_name,
            IsMultiRegionTrail=False
        )
        trail_arn = response['TrailARN']
        print(f"✓ Created CloudTrail: {trail_name}")
        print(f"  Trail ARN: {trail_arn}")
        
        # Start logging
        cloudtrail.start_logging(Name=trail_arn)
        print(f"✓ Started logging for trail: {trail_name}")
        
        return response
    except Exception as e:
        print(f"Error creating CloudTrail: {e}")

# ============================================
# Main execution
# ============================================

def main():
    print("\n=== Creating S3 Buckets and Configurations ===\n")
    
    # Step 1: Create main bucket
    print("Step 1: Creating main bucket...")
    create_bucket(BUCKET_NAME, 'us-east-1')
    
    # Step 2: Enable encryption
    print("\nStep 2: Enabling encryption...")
    put_bucket_encryption(BUCKET_NAME, KMS_KEY_ID)
    
    # Step 3: Apply initial policy
    print("\nStep 3: Applying initial policy...")
    put_bucket_policy(BUCKET_NAME, 's3-policy.json')
    
    # Step 4: Create CloudTrail
    print("\nStep 4: Creating CloudTrail...")
    create_cloudtrail('polystudent-trail', BUCKET_NAME)
    
    # Step 5: Enable versioning on main bucket
    print("\nStep 5: Enabling versioning on main bucket...")
    put_bucket_versioning(BUCKET_NAME)
    
    # Step 6: Create backup bucket
    print("\nStep 6: Creating backup bucket...")
    create_bucket(BACKUP_BUCKET_NAME, 'ca-central-1')
    
    # Step 7: Enable encryption on backup bucket
    print("\nStep 7: Enabling encryption on backup bucket...")
    put_bucket_encryption(BACKUP_BUCKET_NAME, KMS_KEY_ID)
    
    # Step 8: Enable versioning on backup bucket
    print("\nStep 8: Enabling versioning on backup bucket...")
    put_bucket_versioning(BACKUP_BUCKET_NAME)
    
    # Step 9: Apply replication policy to backup bucket
    print("\nStep 9: Applying replication policy to backup bucket...")
    put_bucket_policy(BACKUP_BUCKET_NAME, 'enable-replica.json')
    
    # Step 10: Update main bucket policy for replication
    print("\nStep 10: Updating main bucket policy for replication...")
    put_bucket_policy(BUCKET_NAME, 's3-policy-update.json')
    
    # Step 11: Configure replication
    print("\nStep 11: Configuring replication...")
    put_bucket_replication(BUCKET_NAME, 's3-replication.json')
    
    print("\n=== Setup Complete! ===\n")

if __name__ == "__main__":
   main()
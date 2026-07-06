"""
AWS Lambda entry point.

Triggered by an S3 `ObjectCreated` event on the raw-data bucket. Downloads the
uploaded CSV, cleans it using `utils.data_cleaning`, uploads the cleaned file to
the processed-data bucket, records metadata in RDS, and pushes a completion
message onto an SQS queue for downstream consumers.
"""

import io
import json
import os
import urllib.parse

import boto3
import pandas as pd

from src.utils.data_cleaning import clean_dataframe
from src.db import insert_job_metadata

s3_client = boto3.client("s3")
sqs_client = boto3.client("sqs")

PROCESSED_BUCKET = os.environ.get("PROCESSED_BUCKET")
SQS_QUEUE_URL = os.environ.get("SQS_QUEUE_URL")


def lambda_handler(event, context):
    results = []

    for record in event.get("Records", []):
        bucket = record["s3"]["bucket"]["name"]
        key = urllib.parse.unquote_plus(record["s3"]["object"]["key"])

        raw_obj = s3_client.get_object(Bucket=bucket, Key=key)
        raw_df = pd.read_csv(io.BytesIO(raw_obj["Body"].read()))

        rows_before, cols_before = raw_df.shape
        cleaned_df = clean_dataframe(raw_df)
        rows_after, cols_after = cleaned_df.shape

        processed_key = f"processed/{os.path.basename(key)}"
        buffer = io.StringIO()
        cleaned_df.to_csv(buffer, index=False)
        s3_client.put_object(
            Bucket=PROCESSED_BUCKET,
            Key=processed_key,
            Body=buffer.getvalue(),
        )

        job_id = insert_job_metadata(
            source_key=key,
            rows_before=rows_before,
            rows_after=rows_after,
            cols_before=cols_before,
            cols_after=cols_after,
            status="PROCESSED",
        )

        if SQS_QUEUE_URL:
            sqs_client.send_message(
                QueueUrl=SQS_QUEUE_URL,
                MessageBody=json.dumps(
                    {
                        "job_id": job_id,
                        "processed_key": processed_key,
                        "rows_after": rows_after,
                        "cols_after": cols_after,
                    }
                ),
            )

        results.append(
            {
                "job_id": job_id,
                "source_key": key,
                "processed_key": processed_key,
                "rows_before": rows_before,
                "rows_after": rows_after,
            }
        )

    return {"statusCode": 200, "body": json.dumps(results)}

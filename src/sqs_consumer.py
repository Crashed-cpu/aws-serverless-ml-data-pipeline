"""
Downstream worker that polls the SQS queue for completed processing jobs and
finalizes them (marks status COMPLETED in RDS).

In a fuller implementation, this is where you would kick off an AWS Glue crawl,
an Athena query, or a SageMaker training job for the newly processed dataset.
Run as a standalone script, or adapt into its own Lambda triggered by SQS.
"""

import json
import os
import time

import boto3

from src.db import update_job_status

sqs_client = boto3.client("sqs")
SQS_QUEUE_URL = os.environ.get("SQS_QUEUE_URL")


def poll_queue(max_messages: int = 5, wait_time_seconds: int = 10):
    """Long-poll the SQS queue and process any available messages once."""
    response = sqs_client.receive_message(
        QueueUrl=SQS_QUEUE_URL,
        MaxNumberOfMessages=max_messages,
        WaitTimeSeconds=wait_time_seconds,
    )

    messages = response.get("Messages", [])
    for message in messages:
        body = json.loads(message["Body"])
        job_id = body["job_id"]

        print(f"Finalizing job {job_id} -> processed_key={body['processed_key']}")
        update_job_status(job_id, status="COMPLETED")

        sqs_client.delete_message(
            QueueUrl=SQS_QUEUE_URL,
            ReceiptHandle=message["ReceiptHandle"],
        )

    return len(messages)


def run_forever(poll_interval_seconds: int = 5):
    """Continuously poll the queue. Intended to run in a small worker process/container."""
    print("SQS consumer started. Polling for messages...")
    while True:
        processed = poll_queue()
        if processed == 0:
            time.sleep(poll_interval_seconds)


if __name__ == "__main__":
    run_forever()

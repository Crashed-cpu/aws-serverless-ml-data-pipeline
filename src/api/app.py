"""
API Gateway (Lambda proxy integration) handler.

Exposes two simple REST endpoints:
  POST /upload  -> accepts a base64-encoded CSV payload and stores it in the
                    raw-data S3 bucket, kicking off the pipeline via the S3 event.
  GET  /status  -> returns the status of a job by job_id from RDS.

Deploy this as its own Lambda function behind API Gateway, separate from the
S3-triggered `lambda_function.py`.
"""

import base64
import json
import os
import uuid

import boto3

from src.db import get_connection

s3_client = boto3.client("s3")
RAW_BUCKET = os.environ.get("RAW_BUCKET")


def _response(status_code: int, body: dict):
    return {
        "statusCode": status_code,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body),
    }


def handle_upload(event):
    try:
        payload = json.loads(event.get("body") or "{}")
        file_content_b64 = payload["file_content_base64"]
        file_name = payload.get("file_name", f"{uuid.uuid4()}.csv")
    except (KeyError, json.JSONDecodeError):
        return _response(400, {"error": "Expected JSON body with 'file_content_base64' and optional 'file_name'."})

    file_bytes = base64.b64decode(file_content_b64)
    key = f"raw/{file_name}"

    s3_client.put_object(Bucket=RAW_BUCKET, Key=key, Body=file_bytes)

    return _response(202, {"message": "File accepted for processing.", "s3_key": key})


def handle_status(event):
    params = event.get("queryStringParameters") or {}
    job_id = params.get("job_id")
    if not job_id:
        return _response(400, {"error": "Missing required query parameter 'job_id'."})

    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT job_id, source_key, status, rows_before, rows_after, created_at "
                "FROM job_metadata WHERE job_id = %s",
                (job_id,),
            )
            row = cursor.fetchone()
    finally:
        connection.close()

    if not row:
        return _response(404, {"error": f"No job found with job_id={job_id}"})

    row["created_at"] = str(row["created_at"])
    return _response(200, row)


def lambda_handler(event, context):
    route_key = event.get("routeKey") or f"{event.get('httpMethod')} {event.get('path')}"

    if "upload" in route_key.lower() and event.get("httpMethod") == "POST":
        return handle_upload(event)
    if "status" in route_key.lower() and event.get("httpMethod") == "GET":
        return handle_status(event)

    return _response(404, {"error": "Route not found.", "routeKey": route_key})

"""
Amazon RDS helper functions for recording pipeline job metadata.

Uses PyMySQL for a MySQL-compatible RDS instance. Connection details are read
from environment variables so the same code works both locally (with a test DB)
and inside a deployed Lambda function.
"""

import os
import uuid
from datetime import datetime, timezone

import pymysql


def get_connection():
    """Open a connection to the RDS instance using environment variables."""
    return pymysql.connect(
        host=os.environ["DB_HOST"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        database=os.environ["DB_NAME"],
        cursorclass=pymysql.cursors.DictCursor,
        connect_timeout=10,
    )


def insert_job_metadata(
    source_key: str,
    rows_before: int,
    rows_after: int,
    cols_before: int,
    cols_after: int,
    status: str = "PROCESSED",
) -> str:
    """
    Insert a new row into job_metadata for a completed cleaning job.
    Returns the generated job_id.
    """
    job_id = str(uuid.uuid4())
    created_at = datetime.now(timezone.utc)

    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO job_metadata
                    (job_id, source_key, rows_before, rows_after,
                     cols_before, cols_after, status, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    job_id,
                    source_key,
                    rows_before,
                    rows_after,
                    cols_before,
                    cols_after,
                    status,
                    created_at,
                ),
            )
        connection.commit()
    finally:
        connection.close()

    return job_id


def update_job_status(job_id: str, status: str) -> None:
    """Update the status of an existing job (e.g. to COMPLETED)."""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "UPDATE job_metadata SET status = %s WHERE job_id = %s",
                (status, job_id),
            )
        connection.commit()
    finally:
        connection.close()

"""
Small CLI helper to upload a local CSV file to the raw-data S3 bucket, which
kicks off the pipeline via the configured S3 event trigger.

Usage:
    python scripts/upload_to_s3.py path/to/local_file.csv
"""

import argparse
import os
import sys

import boto3


def main():
    parser = argparse.ArgumentParser(description="Upload a raw CSV to the pipeline's S3 bucket.")
    parser.add_argument("file_path", help="Path to the local CSV file to upload.")
    parser.add_argument(
        "--bucket",
        default=os.environ.get("RAW_BUCKET"),
        help="Target S3 bucket (defaults to RAW_BUCKET env var).",
    )
    args = parser.parse_args()

    if not args.bucket:
        print("Error: no bucket specified. Pass --bucket or set RAW_BUCKET.", file=sys.stderr)
        sys.exit(1)

    if not os.path.isfile(args.file_path):
        print(f"Error: file not found: {args.file_path}", file=sys.stderr)
        sys.exit(1)

    file_name = os.path.basename(args.file_path)
    key = f"raw/{file_name}"

    s3_client = boto3.client("s3")
    s3_client.upload_file(args.file_path, args.bucket, key)

    print(f"Uploaded '{args.file_path}' to s3://{args.bucket}/{key}")


if __name__ == "__main__":
    main()

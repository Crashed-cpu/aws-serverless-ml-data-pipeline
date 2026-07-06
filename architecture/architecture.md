# Architecture Walkthrough

## 1. Ingestion — Amazon S3 + API Gateway

- Raw CSV files land in an S3 bucket (`RAW_BUCKET`), either uploaded directly by a
  client or through a REST endpoint exposed via **API Gateway**, which proxies the
  request to a small Lambda (`src/api/app.py`) that validates the request and stores
  the file in S3.
- S3 versioning and server-side encryption (SSE-S3) are enabled on the bucket to keep
  raw data safe and recoverable.

## 2. Processing — AWS Lambda

- An S3 `ObjectCreated` event triggers `src/lambda_function.py`.
- The function loads the file into a Pandas DataFrame and calls
  `clean_dataframe()` from `src/utils/data_cleaning.py`, which:
  - Fills or drops missing values depending on column type
  - Removes statistical outliers using the IQR method
  - One-hot encodes categorical columns
  - Applies Min-Max normalization to numeric columns
- The cleaned DataFrame is written back to a `PROCESSED_BUCKET` in S3.

## 3. Metadata — Amazon RDS

- `src/db.py` opens a connection to an RDS instance and inserts a row into
  `job_metadata` (see `scripts/create_tables.sql`) recording:
  - Job ID, source file key, row/column counts before and after cleaning,
    processing timestamp, and status.

## 4. Decoupling — Amazon SQS

- After processing, the Lambda pushes a JSON message (job ID + processed file key)
  onto an SQS queue.
- `src/sqs_consumer.py` represents a downstream worker (could itself be a Lambda or a
  long-running process) that polls the queue and marks the job `COMPLETED` in RDS —
  simulating where a Glue crawl, Athena query, or SageMaker training job would be
  kicked off next.

## 5. Security

- All Lambda functions run under a scoped IAM execution role limited to:
  - `s3:GetObject` / `s3:PutObject` on the two named buckets
  - `sqs:SendMessage` / `sqs:ReceiveMessage` on the one named queue
  - Access to RDS credentials via environment variables / Secrets Manager (in a full
    production setup, Secrets Manager would replace plain environment variables).

## 6. Future Scope

- **AWS Glue**: crawl the `processed-data` bucket to keep the Data Catalog current.
- **Amazon Athena**: run ad-hoc SQL directly over the processed CSV/Parquet files.
- **Amazon SageMaker**: consume the cleaned dataset for training and tuning jobs.

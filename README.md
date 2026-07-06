# Serverless Data Preprocessing Pipeline for ML Workloads on AWS

A serverless, event-driven pipeline that automatically ingests raw datasets, cleans and
transforms them using Pandas/NumPy, and stores analysis-ready output — built as part of
an AWS ML Engineer internship at **GRRAS Solutions Pvt. Ltd.**

## Problem Statement

Raw datasets collected for ML training are often inconsistent, contain missing values,
and require manual cleaning before use. This is slow, error-prone, and does not scale as
data volume grows.

## Objective

Design a serverless pipeline on AWS that:
1. Accepts raw data uploads (CSV) via **Amazon S3** / **API Gateway**
2. Automatically cleans, transforms, and validates the data using **AWS Lambda**
   (Pandas + NumPy)
3. Queues heavier / batch jobs through **Amazon SQS** for asynchronous processing
4. Persists structured metadata and job status in **Amazon RDS**
5. Produces analysis-ready output that can later be cataloged with **AWS Glue**,
   queried via **Athena**, and used to train models on **SageMaker**

## Architecture

```
Client / API Gateway
        │
        ▼
   Amazon S3  (raw-data bucket)
        │  (S3 event trigger)
        ▼
   AWS Lambda  (clean_and_transform)
        │
        ├──► Amazon S3  (processed-data bucket)
        ├──► Amazon SQS  (batch-jobs queue)  ──► SQS Consumer (worker) ──► Amazon RDS
        └──► Amazon RDS  (job metadata)
```

See [`architecture/architecture.md`](architecture/architecture.md) for a detailed
walkthrough of each component.

## Repository Structure

```
serverless-ml-data-pipeline/
├── README.md
├── requirements.txt
├── architecture/
│   └── architecture.md
├── src/
│   ├── lambda_function.py       # S3-triggered Lambda: cleans data, pushes to SQS/RDS
│   ├── sqs_consumer.py          # Worker that polls SQS and finalizes batch jobs
│   ├── db.py                    # RDS connection + metadata helper functions
│   ├── api/
│   │   └── app.py               # API Gateway-style Lambda proxy for status/upload
│   └── utils/
│       └── data_cleaning.py     # Core Pandas/NumPy cleaning & feature-prep logic
├── scripts/
│   ├── upload_to_s3.py          # CLI helper to upload a raw CSV and kick off the pipeline
│   └── create_tables.sql        # RDS schema (job_metadata table)
├── data/
│   └── sample_raw_data.csv      # Sample raw dataset with missing values / outliers
└── tests/
    └── test_data_cleaning.py    # Unit tests for the cleaning module
```

## Tech Stack

| Layer                  | Service / Library                     |
|-------------------------|----------------------------------------|
| Storage                | Amazon S3                              |
| Compute                | AWS Lambda                             |
| Messaging              | Amazon SQS                             |
| Database               | Amazon RDS (MySQL/PostgreSQL)          |
| API                    | Amazon API Gateway                     |
| Data processing        | Python, Pandas, NumPy                  |
| IaC / Access control   | IAM Roles & Policies                   |

## How It Works

1. A raw CSV is uploaded to the `raw-data` S3 bucket (directly, or through the
   `/upload` API Gateway endpoint backed by `src/api/app.py`).
2. The S3 `PUT` event triggers `src/lambda_function.py`.
3. The Lambda function:
   - Downloads the raw file
   - Runs it through `src/utils/data_cleaning.py`:
     - Handles missing values
     - Removes outliers (IQR method)
     - Encodes categorical columns
     - Scales numeric features (Min-Max normalization)
   - Uploads the cleaned dataset to the `processed-data` S3 bucket
   - Writes a job record into RDS (`job_metadata` table) via `src/db.py`
   - Pushes a message onto an SQS queue for any downstream/batch step
4. `src/sqs_consumer.py` polls the queue and marks jobs as `COMPLETED`, simulating a
   decoupled downstream consumer (e.g. triggering a Glue crawl or SageMaker job in a
   fuller implementation).

## Running Locally (Simulation)

This repo is written so the core logic (`data_cleaning.py`) can be run and tested
without any AWS resources, and the AWS-facing modules (`lambda_function.py`, `db.py`,
`sqs_consumer.py`) use `boto3` and are ready to deploy once bucket names, an SQS queue
URL, and RDS credentials are supplied as environment variables.

```bash
pip install -r requirements.txt

# Run the cleaning logic directly on the sample dataset
python -c "
from src.utils.data_cleaning import clean_dataframe
import pandas as pd
df = pd.read_csv('data/sample_raw_data.csv')
print(clean_dataframe(df).head())
"

# Run unit tests
pytest tests/
```

## Environment Variables (for AWS deployment)

| Variable            | Description                                  |
|---------------------|-----------------------------------------------|
| `RAW_BUCKET`        | S3 bucket for raw uploads                     |
| `PROCESSED_BUCKET`  | S3 bucket for cleaned output                  |
| `SQS_QUEUE_URL`     | URL of the batch-jobs SQS queue               |
| `DB_HOST` / `DB_USER` / `DB_PASSWORD` / `DB_NAME` | RDS connection details |

## Future Scope

- Catalog processed data with **AWS Glue** crawlers
- Query cleaned datasets directly with **Amazon Athena**
- Feed processed data into **Amazon SageMaker** for model training and tuning

## Author

**Ayush Saini** — AWS ML Engineer Intern, GRRAS Solutions Pvt. Ltd. (25 May – 24 July 2026)

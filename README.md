# WasteLens AWS

WasteLens AWS is a lightweight Python tool that scans an AWS account for a small set of common cost-waste signals and generates a simple HTML report with estimated monthly savings.

This MVP currently checks for:

- unattached EBS volumes
- unused Elastic IPs
- stopped EC2 instances (informational only)

It supports both:

- **demo mode** for no-credential local testing
- **live mode** for scanning a real AWS account with valid credentials

## Features

- Demo mode with built-in sample datasets
- Live AWS scanning using boto3
- HTML report generation
- Estimated monthly savings summary
- Windows-friendly install and run scripts
- Automated test suite
- Readable local logs

## Safety

WasteLens AWS is **read-only**.

It does **not** create, modify, stop, terminate, or delete AWS resources.  
It only queries AWS APIs and generates local output files.

## Current Checks

### Cost Savings Checks
- **Unattached EBS Volumes**
  - Detects EBS volumes in the `available` state
  - Estimates monthly cost based on fixed MVP pricing assumptions

- **Unused Elastic IPs**
  - Detects Elastic IPs that are not associated with a resource
  - Uses a fixed monthly estimate for unused EIP cost

### Informational Checks
- **Stopped EC2 Instances**
  - Lists EC2 instances in the `stopped` state
  - Included as informational only in the MVP
  - Estimated savings currently shown as `\$0.00`

## Project Structure

```text
wastelens-aws/
├── README.md
├── LICENSE
├── requirements.txt
├── install.bat
├── run.bat
├── config.example.json
├── data/
├── src/
├── tests/
├── logs/
└── reports/
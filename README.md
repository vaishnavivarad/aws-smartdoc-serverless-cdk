
🌐 **Live AWS Cloud Portal:** `https://jr4awbjwyt7onjjomf3ggh36h40gewsy.lambda-url.us-east-1.on.aws/`

---

## 🎯 Real-World Problem Solved
In College Admission Portals, Scholarship Portals, and Bank KYC applications:
- Users upload high-resolution documents/photos (`200 KB–2 MB+`) that exceed the strict **`120 KB` portal size limit**.
- Compressing already-small files (`<= 120 KB`) degrades legibility unnecessarily.
- Malicious executables (`.exe`, `.bat`, `.sh`) can be uploaded by attackers.
- Sudden last-day admission traffic spikes can crash traditional 24/7 EC2 servers and incur high idle hosting bills.

---

## ☁️ Architecture & 6 Advanced AWS Features

| # | AWS Service | Role in SmartDoc Cloud |
|---|---|---|
| **1** | **AWS CDK v2 (`aws-cdk-lib`)** | Infrastructure-as-Code putting infrastructure (`doc_processor_cdk_stack.py`), application code (`lambda_function.py`), and configuration (`cdk.json`, `app.py`) in one place. |
| **2** | **Amazon Cognito (`SmartDocUserPool`)** | User identity & per-user document filtering. |
| **3** | **Amazon S3 (Dual Buckets + AES-256 + 30-Day Lifecycle)** | Separates raw uploads (`Source Bucket`) from verified files (`Processed Bucket`), prevents infinite Lambda loops, encrypts at rest with free `AES-256 (SSE-S3)`, and expires raw uploads after 30 days. |
| **4** | **Amazon SQS + Dead-Letter Queue (DLQ)** | Buffers high-concurrency uploads (`DocumentProcessedQueue`) and isolates rejected/malicious files into `DocumentDeadLetterQueue`. |
| **5** | **AWS Step Functions (`DocumentProcessingStateMachine`)** | Visual workflow state machine orchestrating `Security Validation -> Choice Branch -> 120 KB Smart Threshold -> AES-256 Storage -> SNS Notification`. |
| **6** | **AWS Lambda + DynamoDB + SNS + CloudWatch** | Runs malware/MZ-header firewall, **Smart 120 KB Compression** (compresses `> 120 KB`; preserves 100% quality for `<= 120 KB`), computes `SHA-256` hash, logs status in DynamoDB, monitors latency in CloudWatch, and sends instant confirmation emails via SNS. |

---

## 📁 Project Structure

```text
aws-doc-processor/
├── doc_processor_cdk_stack.py   # AWS CDK Stack (Construct Library + CDK Blocks)
├── app.py                       # AWS CDK App Entrypoint
├── cdk.json                     # AWS CDK Toolkit Configuration
├── requirements.txt             # Python CDK & Boto3 Dependencies
├── lambda_function.py           # AWS Lambda Backend (API + S3 Trigger + 120KB Rule + Security)
├── dashboard.html               # SmartDoc Cloud Web Portal UI
├── aws-live-engine.js           # Optional Local Proxy Server (port 3000)
├── website-deploy.zip           # Ready-to-upload Lambda Deployment Package (~19 KB)
├── deploy-personal-aws.sh       # 1-Click CloudShell Base Pipeline Setup
└── upgrade-advanced-aws.sh      # 1-Click CloudShell 6-Feature Upgrade Script
```

---



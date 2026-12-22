# Claim Matcher

Claim Matcher is an Angular web app written in TypeScript and a Flask API written in Python. It looks up New Zealand addresses, assigns an active service zone, and recommends up to three active repairers. The address reference database and service data are local files bundled with the backend; the application does not call a paid geocoding API.

## Required data files

Create `backend\data` and place all three files there before running the backend, tests that load the real data, building the deployment image, or deploying:

- `repairers.csv` — copy from the supplied data pack.
- `service_zones.geojson` — copy from the supplied data pack.
- `nz_addresses.db` — the Auckland-only demo database is available [at this URL](https://linz-sqlite-db.s3.ap-southeast-2.amazonaws.com/nz_addresses.db). The address preparation script filters to current Auckland-authority addresses, keeping this demo database small enough for Lambda's default 512 MiB `/tmp` storage.

The complete New Zealand database is under 600 MB. It will not fit in Lambda's default 512 MiB `/tmp`; for a production deployment, increase Lambda ephemeral storage (for example, to 1 GiB). At the modeled workload, the additional ephemeral-storage charge is expected to be only a few cents per month. Allow disk space for the database and Docker image build.

## Run locally

Prerequisites: Python 3.12 (Conda is used in the deployment instructions), Node.js 20.19+ or 22.13+, and the data files above.

Install the backend dependencies and start the API in Command Prompt:

```cmd
conda create --name claim-matcher-cdk python=3.12 -y
conda activate claim-matcher-cdk
python -m pip install -r backend\requirements.txt
cd backend
python app.py
```

In another Command Prompt from the repository root run the frontend:

```cmd
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend start
```

The frontend is served at `http://localhost:4200`; the API listens at `http://127.0.0.1:5000`. Useful API routes are `GET /health`, `GET /v1/address/search?q=<text>`, and `POST /v1/locate` with a JSON body such as `{"address":"17 Fantail Place, Avondale, Auckland"}`.

### API examples

Run these with `curl` in Command Prompt, or use `curl.exe` in PowerShell.

Health check:

```sh
curl --location "http://127.0.0.1:5000/health"
```

Response `200`:

```json
{"status":"healthy"}
```

Address search:

```sh
curl --location "http://127.0.0.1:5000/v1/address/search?address=17%20fantail%20place&limit=10"
```

Response `200`:

```json
{"results":[{"address":"17 Fantail Place, Avondale, Auckland","id":"2340690"}]}
```

Locate an address:

```sh
curl --location "http://127.0.0.1:5000/v1/locate" --header "Content-Type: application/json" --data "{\"address\":\"17 Fantail Place, Avondale, Auckland\"}"
```

Response `200` (the `requestId` is generated per request):

```json
{"address":{"confidence":1.0,"input":"17 Fantail Place, Avondale, Auckland","matched":"17 Fantail Place, Avondale, Auckland"},"location":{"lat":-36.900431295916,"lon":174.69366609221},"repairers":[{"distanceKm":0.6087198797513126,"id":"R010","name":"Avondale Auto Repairs"},{"distanceKm":5.653207029230854,"id":"R009","name":"Grey Lynn Panel, Paint & Glass"},{"distanceKm":6.044986450630861,"id":"R007","name":"Mt Eden Collision"}],"requestId":"bef48a13-6e99-434a-b636-f2ed116f2931","zone":{"id":"CEN","name":"Central Auckland","status":"MATCHED"}}
```

## Tests, lint, and formatting

Run these commands from `infrastructure` with the Conda environment active. Install the infrastructure and frontend Node dependencies first if needed:

```cmd
python -m pip install -r ..\backend\requirements.txt
python -m pip install -r requirements-dev.txt
npm.cmd ci
npm.cmd --prefix ..\frontend ci
```

| Command | What it runs |
| --- | --- |
| `npm.cmd run test:backend` | Backend and Lambda runtime pytest suites |
| `npm.cmd run test:frontend` | Angular/Vitest unit tests |
| `npm.cmd run test:cdk` | Frontend production build, backend staging, and CDK synthesis |
| `npm.cmd test` | Backend tests, frontend tests, and CDK synthesis |
| `npm.cmd run lint` | Ruff checks for Python and ESLint checks for frontend TypeScript |
| `npm.cmd run format` | Ruff and Prettier formatters; this changes files |

Review `git diff` after formatting. `npm.cmd run deploy` runs the aggregate test command and lint before deployment; formatting is a separate manual step.

## Infrastructure deployment

The AWS CDK application is in `infrastructure` and deploys to `ap-southeast-2` (Sydney). The new Zealand region was started recently and only allowed to use for the aws accounts who upgrade for advanced features. The browser app is a production Angular build hosted in a private, encrypted S3 bucket behind CloudFront. CloudFront routes `/health` and `/v1/*` to an API Gateway HTTP API and a Lambda container running the Flask API through Mangum. The Lambda image contains the database and service data; it does not download the database from S3 on cold starts. The API stage throttle is shared at 25 requests/second with a burst of 50.

### Deploy

Install Node.js 20.19+ or 22.13+, Python 3.12+, Conda, Docker Desktop/Engine, and AWS CLI v2.32.0 or later. Ensure the three data files are in `backend\data` before CDK synthesis or deployment. In Command Prompt, install the infrastructure and frontend dependencies and Python packages:

```cmd
cd infrastructure
npm.cmd ci
npm.cmd --prefix ..\frontend ci
conda create --name claim-matcher-cdk python=3.12 -y
conda activate claim-matcher-cdk
python -m pip install -r ..\backend\requirements.txt
python -m pip install -r requirements-dev.txt
set AWS_DEFAULT_REGION=ap-southeast-2
aws login --profile claim-matcher
set AWS_PROFILE=claim-matcher
aws sts get-caller-identity
for /f %i in ('aws sts get-caller-identity --query Account --output text') do set ACCOUNT_ID=%i
npx.cmd cdk bootstrap "aws://%ACCOUNT_ID%/ap-southeast-2"
set DEPLOY_ALERT_EMAIL=you@example.com
npm.cmd run deploy -- --parameters "ClaimMatcherStack:AlarmEmail=%DEPLOY_ALERT_EMAIL%" --parameters "ClaimMatcherBudgetStack:BudgetAlertEmail=%DEPLOY_ALERT_EMAIL%"
```

The browser opens for authentication; confirm `aws sts get-caller-identity` reports the intended account. Credentials are temporary and can be renewed with `aws login --profile claim-matcher` when they expire. `set` variables apply only to the current Command Prompt. CDK bootstrap is normally needed once per account/region and is shared by other CDK applications.

`npm.cmd run deploy` runs backend/runtime and frontend unit tests, CDK synthesis, and lint before deployment; formatting is a separate `npm.cmd run format` command. The deploy command passes the alert email to both the application alarm and budget stacks. Confirm the SNS email subscription after deployment. The `WebsiteUrl` stack output is the frontend URL; the API health route is `<WebsiteUrl>/health`, and API routes use the same origin.

### Destroy

From `infrastructure`, remove the application stacks with:

```cmd
npm.cmd run destroy
```

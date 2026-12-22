# Design

## Architecture

```text
Browser
  | HTTPS
  v
CloudFront distribution (HTTP-to-HTTPS redirect; security headers)
  |-- default behavior --> private S3 bucket (Angular app; CloudFront OAC only;
  |                         SSE-S3; block public access)
  `-- /health, /v1/* --> API Gateway HTTP API (HTTPS; API caching disabled)
                         shared throttle: 25 requests/second; burst 50
                                  |
                                  v
                         Lambda container
                         Python Flask API via Mangum
                         bundled SQLite + repairers.csv + service_zones.geojson
                         SQLite copied to /tmp for local reads
                           |             \
                           |              `-- sanitized handler errors --> SNS topic
                           |                                              |
                           |                                              v
                           |                                      email subscription
                           |
                           | assumes
                           v
                   Least-privilege execution role
                   - CloudWatch log writes scoped to the function log group
                   - sns:Publish scoped to the operations topic
                   - no S3 or database permissions
                           |
                           v
                   CloudWatch Logs (7-day retention)

Lambda Errors metric --> CloudWatch alarm (>=1 error in 5 minutes)
                                   |
                                   `--> SNS operations topic --> email subscription

Separate account-wide AWS Budget ($5/month)
  - email at >80% actual spend, >100% actual spend, and >80% forecast spend
  `--> email subscriber (direct budget notification)
```

The CDK application deploys in `ap-southeast-2` (Sydney) for this environment (The new Zealand region was started recently and only allowed to use for the aws accounts who upgrade for advanced features). The browser and API share a CloudFront origin, so production frontend requests need no API key or cross-origin access. The Lambda image contains the address database and service data; the handler copies the database to `/tmp` and queries it locally. No address request is sent to a third-party geocoder.

Address suggestions use the local SQLite dataset. `/v1/locate` confirms an exact address match; a missing match is returned as a manual-referral result rather than inventing coordinates. Zone matching uses active zones whose inclusive validity dates cover the current date in `Pacific/Auckland`. Polygon boundaries count as inside; a point in an interior ring with no other matching zone is referred manually. Overlaps are resolved by lowest numeric priority, then ascending `zone_id`. The latter is a deliberate deterministic tie-break: it is independent of file order and is easy to replace in `_choose_zone` function if the business chooses another policy.

Repairers are filtered to `ACTIVE` and those listing the winning zone. The service ranks by great-circle distance(Haversine formula) and uses higher weekly capacity for equal distances, returning at most three.

## Key decisions and trade-offs

1. **Local LINZ-derived SQLite instead of a paid geocoder.** Bundling a queryable address database avoids per-lookup geocoding charges and vendor data retention questions. The trade-off is that address coverage and freshness depend on the database supplied to a release. To resovle this it is possible to write a script which runs periodically every week or so to sync the database with the latest published LINZ dataset.
2. **CloudFront, S3, API Gateway, and Lambda instead of always-on compute.** This avoids a continuously running server, and managed database for a small demo. CDK owns the infrastructure and `npm.cmd run destroy` removes the application stacks. Lambda's shared concurrency and the API's shared throttle are not per-customer fairness controls.
3. **Immutable bundled data for the demo.** A release stages all three data files into the Lambda image and serves a consistent snapshot. This is straightforward to test and roll back, but claims-team updates currently require validation, an image rebuild, and deployment rather than a self-service publishing workflow. The production ready way to upload these files is to receive the files from s3 bucket or by incorporating a dedicated file upload UI.

## Data issues found and handling

| Input issue | Handling / remaining effect |
| --- | --- |
| The `STH` GeoJSON coordinates were latitude/longitude reversed. | Generic range checks swap axes only when the original order is invalid and the reversed order is valid. |
| The `EST` polygon has an open ring. | The loader warns and skips the invalid feature; it does not edit the source. `R019`/`R020` are consequently not recommendable by their `EST` assignment. `R021` still has `STH`. |
| Old and current `NS` boundaries coexist. | The validity dates select the boundary appropriate to the current New Zealand date. |
| `R007` is duplicated with conflicting values. | The first valid row is retained; the later row is logged and ignored. |
| `R013` has missing coordinates. | The row is skipped with a warning. |
| `R014` contains HTML markup. | Markup and script/style content are stripped before displaying the name. |
| `R008` has a positive latitude and `R017` has swapped coordinates. | Latitude sign normalization and generic coordinate-axis normalization correct these cases. |
| A negative weekly capacity is invalid. | The row is rejected. Status values are trimmed and normalized to uppercase. |
| `R024` uses inactive zone `RDN`; `R025` uses `CBD`, which is not defined in the zone file. | Neither maps to a currently active service zone. Unknown zone IDs are still accepted by the CSV loader, so `R025` loads but cannot be recommended. |

## Cost estimate and limits

The rates were calculated based on Sydney region. These estimates include three monthly ten-minute 20 requests per second storm events and one monthly 100 requests per second abuse hour:

- **1x normal load:** 3,000 lookups/day (90,000/month), plus the events above.
- **10x normal load:** 30,000 lookups/day (900,000/month), plus the events above.
- The model assumes a 1 GiB x86 Lambda, 100 ms average billed duration, 4 KiB accepted API responses, 0.5 KiB throttled responses, and about 0.7 KiB CloudWatch ingestion per invocation.
- **HTTP API requests:** Sydney's first-tier HTTP API rate is USD 1.29/million (first 300 million requests/month). The gateway receives 486,000 requests at 1x (90,000 normal + 36,000 storm + 360,000 abuse) and 1,296,000 at 10x (900,000 + 36,000 + 360,000). Thus the estimates are `486,000 / 1,000,000 × USD 1.29 = USD 0.627` and `1,296,000 / 1,000,000 × USD 1.29 = USD 1.672`, rounded to USD 0.63 and USD 1.67. Throttled requests are conservatively included.
- **API response transfer:** Sydney internet egress is estimated at USD 0.114/GB. Estimate bytes as `(successful responses × 4,096 + throttled responses × 512)`, divide by 1,000,000,000 to get decimal GB, then multiply by USD 0.114. Assuming the 25-RPS stage throttle lets 90,000 of the 360,000 abuse requests reach Lambda, there are 216,000 successful and 270,000 throttled responses at 1x; at 10x there are 1,026,000 successful and 270,000 throttled responses. These give approximately USD 0.12 and USD 0.49, before any applicable data-transfer free allowance.
- **Lambda requests and compute:** Sydney's x86 on-demand rates are USD 0.20/million requests and USD 0.000016667/GB-second. Only requests assumed to pass the throttle invoke Lambda: 216,000 at 1x and 1,026,000 at 10x. Cost is `(invocations / 1,000,000 × USD 0.20) + (invocations × 1 GiB × 0.1 seconds × USD 0.000016667/GB-second)`, approximately USD 0.40 and USD 1.92.
- **CloudWatch:** Sydney standard log ingestion is USD 0.67/GB, log retention is USD 0.033/GB-month, and one standard alarm is USD 0.10/month. At 0.7 KiB of logs per Lambda invocation and seven-day retention, the estimates are about USD 0.20 at 1x and USD 0.60 at 10x, including the alarm and excluding CloudWatch free-tier usage.
- **ECR storage:** Sydney private image storage is USD 0.10/GB-month. The estimate assumes a 1.5 GB image stored for a month: `1.5 GB × USD 0.10 = USD 0.15/month` at either load. Its enough for loading the complete New Zealand address database of less than 600MB. No paid geocoding service is used.
- **S3, SNS, and AWS Budgets:** retain a conservative USD 0.03/month allowance for the small S3 website and low-volume SNS notifications. Sydney S3 Standard storage is USD 0.025/GB-month; AWS Budgets monitoring and email notifications are free.
- **CloudFront:** estimated at USD 0 because the modeled 1.296 million requests and response volume are below its Always Free allowance of 10 million requests and 1 TB per month. The model excludes time-limited API Gateway/Lambda free tiers and does not apply other free data-transfer allowances.

| Component | 1x + storms + abuse | 10x + storms + abuse |
| --- | ---: | ---: |
| HTTP API requests | $0.63 | $1.67 |
| Lambda requests and compute | $0.40 | $1.92 |
| API response transfer | $0.12 | $0.49 |
| ECR image storage | $0.15 | $0.15 |
| CloudWatch logs and alarm | $0.20 | $0.60 |
| S3, SNS, and AWS Budget | $0.03 | $0.03 |
| CloudFront | $0.00 | $0.00 |
| **Estimated total** | **$1.53** | **$4.86** |

## Threat model and production work

| Threat | Current mitigation |
| --- | --- |
| Request flood and cost exhaustion | API Gateway stage throttle, small Lambda runtime, USD 5 AWS Budget alerts, and Lambda error alarm. |
| Address disclosure | Submitted addresses are not persisted or logged; request logging avoids query strings and bodies; CloudWatch retention is seven days. |
| Public storage/origin exposure | S3 blocks public access and uses CloudFront OAC; browser API traffic uses the CloudFront origin. API Gateway itself remains directly reachable. |
| Injection or unsafe display | Request validation, JSON serialization, Angular interpolation escaping, and restrictive response security headers. |
| Excess runtime permissions or leaked credentials | Runtime IAM is scoped to logs and SNS; no secrets are bundled in the image or browser. Deployment credentials remain outside the repository. |

Before insurer production use, add a claims-team data publishing workflow with schema/geospatial validation, review, versioning, and rollback; enforce coordinates-to-zone consistency; test the address dataset's update and process; add per-client abuse controls; and complete privacy, retention, access-control, and operational reviews.

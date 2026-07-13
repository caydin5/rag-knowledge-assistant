# Usage Reports API

The Usage Reports API generates detailed usage analytics for customer accounts. Reports aggregate product consumption data including API calls, active users, storage usage, and compute hours across configurable time periods.

## Generating a Report

To generate a usage report, send a `POST` request to `/api/v1/reports/usage` with the following body:

```json
{
  "customer_name": "Acme Corp",
  "period": "last_month",
  "granularity": "daily",
  "include_breakdown": true
}
```

The `period` field accepts `last_7d`, `last_30d`, `last_month`, `last_quarter`, `last_year`, or a custom range using `start_date` and `end_date` fields in ISO 8601 format. The `granularity` field controls the time bucketing: `hourly`, `daily`, `weekly`, or `monthly`.

## Report Contents

Each report includes the following sections:

- **Summary**: Total API calls, unique active users, peak concurrent sessions, and total storage consumed.
- **Breakdown by Product**: Usage split across workspace management, analytics, integrations, and file storage.
- **Trend Analysis**: Comparison with the previous period showing percentage change for each metric.
- **Overage Alerts**: Any metrics that exceeded the customer's plan limits during the reporting period.

When `include_breakdown` is true, the response includes per-feature usage data. This adds approximately 200ms to report generation time.

## Asynchronous Reports

Reports covering more than 90 days are generated asynchronously. The initial request returns a `202 Accepted` response with a `report_id`. Poll `GET /api/v1/reports/{report_id}` to check the status. When complete, the response includes a download URL valid for 24 hours.

## Export Formats

Reports can be exported as JSON (default), CSV, or PDF. Set the `Accept` header or include a `format` query parameter. PDF reports include charts and are suitable for executive distribution.

## Rate Limits

The usage reports endpoint is rate-limited to 30 requests per minute per API token. Asynchronous report generation is limited to 5 concurrent requests per customer. Exceeding these limits returns a `429 Too Many Requests` response.

## Permissions

Generating usage reports requires the `reports:read` scope on the API token. Customer-level reports are restricted to tokens issued for that specific customer unless the token has the `reports:read:global` scope.

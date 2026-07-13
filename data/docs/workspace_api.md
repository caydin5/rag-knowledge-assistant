# Workspace Management API

The Workspace Management API creates and configures customer workspaces in the SaaS platform. Each workspace is an isolated environment that contains its own set of users, billing settings, and product configuration.

## Authentication

All requests require a valid `Authorization: Bearer <token>` header. Tokens are issued through the OAuth 2.0 client credentials flow. Additionally, write operations (create, update, archive) require an `Idempotency-Key` header to prevent duplicate workspace creation during network retries.

## Creating a Workspace

To create a new workspace, send a `POST` request to `/api/v1/workspaces` with the following body:

```json
{
  "customer_name": "Acme Corp",
  "plan": "standard",
  "region": "us-east-1",
  "admin_email": "admin@acme.com"
}
```

The `customer_name` field must be unique across the platform. The `plan` field accepts `starter`, `standard`, or `enterprise`. The `region` field determines the data residency location. Currently supported regions are `us-east-1`, `us-west-2`, `eu-west-1`, and `ap-southeast-1`.

The API returns a `201 Created` response with the workspace ID and provisioning status. Workspace provisioning is asynchronous and typically completes within 30 seconds.

## Updating a Workspace

To update workspace settings, send a `PATCH` request to `/api/v1/workspaces/{workspace_id}`. Only the fields included in the request body are modified. You can update the plan tier, admin email, billing contact, and display name.

Plan upgrades take effect immediately. Plan downgrades are scheduled for the end of the current billing cycle.

## Archiving a Workspace

Archived workspaces retain their data for 90 days but are not accessible to users. To archive a workspace, send a `DELETE` request to `/api/v1/workspaces/{workspace_id}`. This operation requires the `X-Confirm-Archive: true` header to prevent accidental deletion.

## Rate Limits

Workspace API endpoints are rate-limited to 100 requests per minute per API token. Create operations are further limited to 10 per minute. Exceeding the rate limit returns a `429 Too Many Requests` response with a `Retry-After` header.

## Error Codes

| Status Code | Meaning |
|---|---|
| 400 | Invalid request body or missing required fields |
| 401 | Missing or invalid authentication token |
| 404 | Workspace not found |
| 409 | Workspace name already exists |
| 422 | Validation error (e.g., unsupported region) |
| 429 | Rate limit exceeded |

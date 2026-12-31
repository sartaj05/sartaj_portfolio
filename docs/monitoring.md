# Monitoring handoff

The application exposes `GET /healthz/` with a no-cache JSON response:

```json
{"status":"ok","service":"portfolio"}
```

Render is configured to use this endpoint as the service health check. A scheduled GitHub Actions workflow also checks the live Render URL every 15 minutes and can surface failures through the repository's configured notification settings.

For stronger production alerting, connect the Render service to the team's preferred email, Slack, or incident-management integration. That account-level configuration is intentionally not stored in the repository.

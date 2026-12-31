# Custom domain handoff

The repository is configured for the current Render hostname:

`https://sartaj-portfolio-2hb2.onrender.com`

When a custom domain is ready:

1. Add the domain in Render under the `sartaj-portfolio` service.
2. Create the DNS record Render provides. Keep the exact host and target Render shows.
3. Set `SITE_URL` to the final HTTPS URL, without a trailing slash.
4. Set `CUSTOM_DOMAIN` to the exact hostname, for example `portfolio.example.com`.
5. Add the custom origin to `CSRF_TRUSTED_ORIGINS` if the contact form is served from that domain.
6. Redeploy, then verify the homepage, canonical URL, `robots.txt`, `sitemap.xml`, and contact form on the final hostname.

The DNS record, domain purchase, and Render verification must be completed in the hosting and DNS accounts; they cannot be completed by a repository commit alone.

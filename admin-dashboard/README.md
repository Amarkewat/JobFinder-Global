# Local administration

The UI runs in the shared Next.js process at [localhost:3000/admin](http://localhost:3000/admin). This keeps one JS runtime and one styling system. Its [page](../frontend/src/app/admin/) uses the [module registry, form renderer and dashboard](../frontend/src/components/admin/).

## Operator walkthrough

1. Add the employer under Companies. This immediately creates a public profile.
2. Register a Job source and select the correct kind. Check identity, then record Permissions with the evidence URL, collection, storage, reuse, republication and commercial scope and expiry before enabling it. Check policy in Job sources.
3. Website review tracks employer identity. The scanner can perform authorized requests and save previews for review. Scan history includes operator and scanner results. Keep scheduling and automatic release off. See [automation](../docs/AUTOMATION.md).
4. Add an actual vacancy under Job vacancies. Use the specific application URL. Review its full details, employer and source records. Choose Verify only after confirming the destination, terms and closing date.
5. Under Verification queue → Verified choose Add to queue. In Publishing queue choose Publish. Confirm the result in the public directory.
6. Archive closed roles. Editing a job returns it to pending. Use Settings to pause new publication and Blocked websites to suppress matching sources and application URLs.
7. Review contact messages locally. Delete sensitive submissions when no longer needed. Deletion requires confirmation. Backups may still contain older records.

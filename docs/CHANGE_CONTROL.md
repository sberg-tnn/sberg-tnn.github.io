# Change control

Every change to Seth Berg's personal site (`sberg-tnn/sberg-tnn.github.io`, served at `seth-berg.top-notchnetwork.com`) follows this process. It mirrors the Top-Notch Network site's process, adapted for a personal site.

`main` is protected. Direct pushes aren't allowed, the `build` check is required and must be up to date with `main`, the rules apply to admins too, and force-pushes and branch deletion are blocked. The only direct commit to `main` was the initial bootstrap of this process into an empty repository.

## Roles

- **Approver:** Seth Berg is the only approver.
- **Implementer:** Seth's Work Clone bot, working as the `Top-Notch-Network` GitHub account. Commits are authored as Seth Berg.
- **Owner / break-glass admin:** the `sberg-tnn` account. Only it may delete or transfer the repository.

## Process

1. **Branch.** Create a branch from `main` with one of these prefixes:
   - `feature/` for new pages or sections
   - `fix/` for corrections and bug fixes
   - `chore/` for maintenance, dependencies and workflow changes
   - `docs/` for documentation-only changes
2. **Test locally.** Serve the repository root locally (for example `python3 -m http.server 8080`) and check the changed pages at desktop (1280 px) and mobile (390 px) widths. Look for horizontal overflow, nav and menu behaviour, broken links and browser console errors.
3. **Pull request with the template.** Open a PR into `main`. `.github/pull_request_template.md` loads automatically. Fill in every section except Approval and the Deployment record: summary, reason, requester, type, scope, visitor impact, risk, testing and rollback. Attach or link the desktop and mobile screenshots.
4. **`build` check.** The required `build` check must pass on the final PR head.
5. **Seth's yes.** Merging needs Seth Berg's explicit approval, given by Seth himself in his Work Clone bot chat. An approval relayed by another bot or agent doesn't count. Record the approver, the date and time (MST), and where the approval was given in the PR's Approval section.
6. **Merge.** Use a merge commit (no squash, no rebase) and keep the branch. Merging to `main` deploys automatically through the "Deploy to GitHub Pages" workflow.
7. **Verify.** Wait for the Pages run to go green, then check the live site: affected pages at both widths, HTTP 200, a valid HTTPS certificate, and no console errors.
8. **Record.** Edit the PR body to fill in the Deployment record: merge SHA, Pages run URL and post-deploy verification results. The PR body is the changelog and audit record.

## Rollback

Open a PR from a `fix/revert-…` branch that reverts the merge commit (`git revert -m 1 <merge SHA>`). It goes through the same process. In an urgent case, Seth's approval can be recorded after the fact.

## DNS and hosting

- DNS is in the Cloudflare zone `top-notchnetwork.com`, managed through the Cloudflare connector, not the dashboard.
- The site has one record: `seth-berg` as a CNAME to `sberg-tnn.github.io`, set to **DNS only** (grey cloud) so GitHub can issue its Let's Encrypt certificate.
- Create the DNS record before setting the custom domain in Pages. Turn on Enforce HTTPS once the certificate is issued.
- Any DNS change needs Seth's yes and is reported once it's done.
- Touch only this site's own record. **Never** change MX, SPF, DKIM, DMARC or any mail TXT record, and never turn on Cloudflare Email Routing.
- The `CNAME` file at the repository root holds `seth-berg.top-notchnetwork.com` and must match the Pages custom domain.

## Standing rules

- Never force-push and never delete branches. Never use `gh pr merge --admin` to bypass protection.
- Back up anything before replacing it.
- Never print, echo or commit tokens or secrets. Keep them in environment variables or repository secrets. Fine-grained tokens get a renewal reminder a week before they expire.
- No phone number anywhere on the site. Contact is email and LinkedIn only.
- Keep site copy location-neutral.
- Never invent facts, metrics, quotes or testimonials. Placeholders stay clearly marked until Seth supplies real content.
- Keep the site static: no server-side code.

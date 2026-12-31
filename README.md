# Co-op HQ

A co-op search dashboard: live postings, tracker, and coding and interview practice. Static site on GitHub Pages, no build step.

- `index.html`, `host.js`: the page, and the layer that stores data on the device and syncs it
- `setup.sql`: the one table and two functions it needs in Supabase
- `tools/`: reads 19 public internship lists and 146 company job boards, scores each posting, and sends new ones to Discord
- `.github/workflows/site.yml`: refreshes `feed.json` every three hours and deploys the site

U of T Co-op Portal openings are never in `feed.json`. The clipper extension saves them to the private store under `portal/`, and the page adds them to the list.

No personal data lives in this repo. Applications, notes and code sit in your own Supabase project, behind a private link.

## Setup

1. Settings, Pages, Source: **GitHub Actions**.
2. For Discord alerts, add a repository secret called `DISCORD_WEBHOOK` with the webhook address.
3. Run `setup.sql` in a Supabase project. Put that project's URL and publishable key in `CFG` at the top of `host.js`.

## Signing in

- One password, set in Kit under Sign-in. No email. The browser sends only a slow hash of it.
- Without "Keep me signed in", everything stays in that tab and the session ends after six hours at most.
- Ten wrong tries lock sign-in for 15 minutes. Devices already signed in keep working.
- A free Supabase project pauses after about a week without use. To prevent that, add a private link as a repository secret called `HQ_LINK`.
- Discord gets postings that score 60 or more. Change that with a repository variable called `MIN_SCORE`.

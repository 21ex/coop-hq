# Co-op HQ

A co-op search dashboard: live postings, tracker, and coding and interview practice. Static site on GitHub Pages, no build step.

- `index.html`, `host.js`: the page, and the layer that stores data on the device and syncs it
- `setup.sql`: the one table and two functions it needs in Supabase
- `tools/`: reads 19 public internship lists and 146 company job boards, scores each posting, and sends new ones to Discord
- `.github/workflows/site.yml`: refreshes `feed.json` every three hours and deploys the site

No personal data lives in this repo. Applications, notes and code sit in your own Supabase project, behind a private link.

## Put it online

1. Make a **public** repo on GitHub called `coop-hq`, with nothing in it.
2. In this folder:

       git init -b main
       git add .
       git commit -m "Co-op HQ"
       git remote add origin https://github.com/YOUR_NAME/coop-hq.git
       git push -u origin main

3. In the repo: Settings, Pages, Source: **GitHub Actions**.
4. For Discord alerts: Settings, Secrets and variables, Actions, New repository secret. Name it `DISCORD_WEBHOOK` and paste your webhook address.
5. Actions tab, Site, Run workflow. In a minute or two the site is at `https://YOUR_NAME.github.io/coop-hq/`.
6. Open it, press **Set up syncing**, and follow the three steps there. Then choose your backup file.
7. In Kit, under Your devices, scan the code with your phone and add it to the home screen.

## Good to know

- Your private link is the key to your data. Kit can make a new one, which cuts off every other device until you open the new link there.
- Lost the link everywhere? Run the setup again from the site with the same Supabase project. Your data stays.
- Free Supabase projects pause after about a week without use. To prevent that, add your private link as a repository secret called `HQ_LINK`.
- Discord sends postings that score 60 or more. To change it, add a repository variable called `MIN_SCORE`.

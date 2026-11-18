# Running the live dashboard on your shift

Dashboard: https://git.soma.salesforce.com/pages/shubha-v/qb-sev1-dashboard/

Whoever is on duty keeps the live tabs fresh from their own machine. Several people can be on the rota;
a guard skips a refresh if someone else already did one a few minutes ago.

## One-time setup
1. Ask the repo owner to add you as a collaborator with **Write** access (Settings -> Collaborators) and accept the invite.
2. Clone it over SSH and work from inside the clone:
   ```bash
   git clone git@git.soma.salesforce.com:shubha-v/qb-sev1-dashboard.git
   cd qb-sev1-dashboard
   ```
3. Start Claude Code in that folder with the **OrgCS** MCP and the **Slack read** tools authenticated.
   Run `/salesforce-trust-foundations:mcp-auth` if a tool says it is not authenticated.

## Your shift
- **CIC monitor (every 10 min):** `/loop 10m /cic-monitor`
- **Live Sev1 roster (a few times a shift):** `/live-sev1`
- Keep the laptop awake and online (`caffeinate -dims`).
- Both are read-only against OrgCS and Slack. Do not post in Slack and do not commit anything except the data files the skill publishes.

## Handoff
Outgoing: stop your loop. Incoming: start yours. A short overlap is safe. The page shows who refreshed last
and turns red with STALE after 25 minutes without a refresh.

## Not shared
The 9 PM daily `data.json` update runs from the owner's machine (launchd). It is not part of the shift.

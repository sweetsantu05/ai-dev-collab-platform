# Engineering analytics and exports

Open **Analytics** in an active workspace. The selected project and UTC date range are in the URL. The default is the previous 29 days plus today. Select up to 93 inclusive UTC dates.

| Metric | Definition |
|---|---|
| Daily completions | Currently completed, unarchived issues in active projects, grouped by their last recorded completion date. This does not count earlier completions of an issue that was reopened. |
| Mean lead time | Average hours from issue creation to last recorded completion for the displayed completions with valid timestamps. The sample size is shown. An issue created as done has zero elapsed time. Older inconsistent timestamps are omitted from the average. |
| Current states and overdue | A live snapshot of unarchived issues in the selected scope. Overdue means the due date precedes the current UTC date and the status is neither done nor cancelled. |
| Current assigned work | Count of open issues assigned to current workspace members. The page shows at most 50 members with assignments. Unassigned issues still count in current issue status. |
| Sprint estimates | The 50 most recent sprints with planned dates overlapping the selected dates. Estimated and completed points reflect currently linked, unarchived issues. Completing a sprint returns unfinished work to backlog, so this is not a historical commitment metric. |
| Reviews and findings | Counts of reviews submitted in the period by current status. Finding severity and resolution use current finding state from the latest 500 completed reviews submitted in that range. |
| Assistant and repository activity | Assistant requests by current status whose last update falls in the period, retained signed webhook deliveries by event type, and current repository connection count. |

Intelligence activity is workspace-wide because the current review and assistant records have no project relationship. It is hidden when a project filter is active. There is no historical finding resolution trend or precise cycle time from the moment work started in older data.

Owners and admins can download bounded CSV or JSON for current projects, current issues, sprints in the period, or the issue analytics summary. Exports are limited to 500 rows and scoped by workspace and optional project. CSV cells with formula prefixes are escaped, and both response formats disable caching. JSON preserves original text. The API applies a 15-request per five-minute peer limit to exports.

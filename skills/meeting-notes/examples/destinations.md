# Destinations

Example only (invented). First row whose keyword appears in the meeting title wins (case-insensitive). Nothing matches → the fallback rule, then Miscellaneous.

| Destination · bucket | Title keywords | Conventions |
|---|---|---|
| Wendy Site Build · Team Building Meetings | team building, crew meeting, toolbox talk | `conventions/wendy-site-build.md` § Group |
| Wendy Site Build · Individual Meeting Notes | Wendy, site build, town hall | `conventions/wendy-site-build.md` § Individual |
| Miscellaneous (category chosen from content) | (default) | `conventions/miscellaneous.md` |

## Fallback rules (before Miscellaneous)

If no keyword matched and at least two members of `people.md` § Crew are speakers or are addressed by name, route to Team Building Meetings.

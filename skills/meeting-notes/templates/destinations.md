# Destinations

First row whose keyword appears in the meeting title wins (case-insensitive). Nothing matches → the fallback rules, then Miscellaneous. Add rows with `meeting-notes update`.

| Destination · bucket | Title keywords | Conventions |
|---|---|---|
| Miscellaneous (category chosen from content) | (default) | `conventions/miscellaneous.md` |

## Fallback rules (before Miscellaneous)

None yet. Example: "if no keyword matched and at least two members of `people.md` § Lab group are speakers or addressed by name, route to Lab Group Meetings."

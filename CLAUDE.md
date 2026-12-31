# TSRS Portal rules

## Google Drive sources

Never use a file from Google Drive that sits in a Draft or Archive folder, at any level, for anything in the portal. This covers data, charts, gage rules, links and references.

- Check every parent folder before using a file. Any folder name containing "draft" or "archiv" (Drafts, Archive, 09_ARCHIVE) rules it out.
- If the folder cannot be confirmed, do not use the file.
- If the only copy is in one of those folders, leave the information out and say so.

The tracker sync enforces this in `google/gage-tracker-sync.gs` and again in `supabase/functions/gage-sync/sync.js`. Keep both checks.

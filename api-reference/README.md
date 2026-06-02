# Portable API Reference

Drop-in "menu" of the public APIs in this catalog, generated from the project's
[`README.md`](../README.md). Copy whichever file fits a project so you — or an AI
assistant reading it as context — can quickly see what APIs exist for what
purpose and wire up access.

| File | What's in it | Grab it when |
|---|---|---|
| [`all-apis.md`](all-apis.md) | Every API, full details (Description, Auth, HTTPS, CORS) | You want the complete list to choose from |
| [`simple.md`](simple.md) | Trimmed: API · What it's for · Auth | You just want to scan and pick something fast |
| [`no-auth.md`](no-auth.md) | Only APIs that need **no key or OAuth** | You want zero-setup data access |

Each file is self-contained, starts with a category index, and links every API
name to its docs.

## Regenerating

Re-run after the catalog changes to refresh all three files:

```bash
python3 scripts/generate_api_reference.py
```

No third-party dependencies — standard library only.

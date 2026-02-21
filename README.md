# amcr-github-connector

Fetches open GitHub issues assigned to a user, and open PRs assigned to that user where the author is someone else. Outputs JSON to stdout.

## Setup

```bash
pip install -r requirements.txt
```

Copy `config.yaml` and fill in your values:

```yaml
repo_owner: ARUP-CAS
repo_name: aiscr-webamcr
assignee: your-github-username
github_token: your-token  # optional, but avoids rate limiting (60 req/hour unauthenticated)
```

A GitHub token can be created at **Settings → Developer settings → Personal access tokens**. Read-only access to public repos requires no special scopes.

## Usage

```bash
python github_issues.py
```

Output is a JSON object with two sections:

- `open_issues_assigned_to_assignee` — issues (excluding PRs) assigned to the configured user
- `open_prs_assigned_to_assignee_authored_by_others` — PRs assigned to the user but opened by someone else

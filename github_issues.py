#!/usr/bin/env python3
"""
Fetch GitHub issues assigned to a user and PRs assigned to that user where author is not that user.
Configuration is loaded from config.yaml.
"""

import json
import os
import sys
import yaml
import requests

CONFIG_FILE = os.path.join(os.path.dirname(__file__), "config.yaml")
BASE_URL = "https://api.github.com"


def load_config(path=CONFIG_FILE):
    with open(path) as f:
        cfg = yaml.safe_load(f)
    required = {"repo_owner", "repo_name", "assignee"}
    missing = required - cfg.keys()
    if missing:
        print(f"Error: missing keys in config.yaml: {', '.join(missing)}", file=sys.stderr)
        sys.exit(1)
    return cfg["repo_owner"], cfg["repo_name"], cfg["assignee"], cfg.get("github_token")


REPO_OWNER, REPO_NAME, ASSIGNEE, GITHUB_TOKEN = load_config()


def get_headers():
    headers = {"Accept": "application/vnd.github+json"}
    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"
    return headers


def paginate(url, params=None):
    """Yield all items across paginated GitHub API responses."""
    if params is None:
        params = {}
    params = {**params, "per_page": 100, "page": 1}
    while True:
        response = requests.get(url, headers=get_headers(), params=params)
        response.raise_for_status()
        items = response.json()
        if not items:
            break
        yield from items
        if "next" not in response.links:
            break
        params["page"] += 1


def get_issues_assigned_to(owner, repo, assignee):
    """Return open issues (excluding PRs) assigned to the given user."""
    url = f"{BASE_URL}/repos/{owner}/{repo}/issues"
    params = {"assignee": assignee, "state": "open"}
    issues = []
    for item in paginate(url, params):
        # GitHub returns PRs in the issues endpoint; filter them out
        if "pull_request" not in item:
            issues.append(item)
    return issues


def get_prs_assigned_but_not_authored(owner, repo, assignee):
    """Return open PRs assigned to assignee where the author is not the assignee."""
    url = f"{BASE_URL}/repos/{owner}/{repo}/pulls"
    params = {"state": "open"}
    prs = []
    for pr in paginate(url, params):
        assignees = [a["login"] for a in pr.get("assignees", [])]
        author = pr["user"]["login"]
        if assignee in assignees and author != assignee:
            prs.append(pr)
    return prs


def format_issue(issue):
    return {
        "number": issue["number"],
        "title": issue["title"],
        "url": issue["html_url"],
        "state": issue["state"],
        "labels": [l["name"] for l in issue.get("labels", [])],
        "created_at": issue["created_at"],
        "updated_at": issue["updated_at"],
        "body": issue.get("body") or "",
    }


def format_pr(pr):
    return {
        "number": pr["number"],
        "title": pr["title"],
        "url": pr["html_url"],
        "state": pr["state"],
        "author": pr["user"]["login"],
        "labels": [l["name"] for l in pr.get("labels", [])],
        "created_at": pr["created_at"],
        "updated_at": pr["updated_at"],
        "body": pr.get("body") or "",
    }


def main():
    if not GITHUB_TOKEN:
        print(
            "Warning: github_token not set in config.yaml. Requests will be rate-limited (60/hour).",
            file=sys.stderr,
        )

    issues = get_issues_assigned_to(REPO_OWNER, REPO_NAME, ASSIGNEE)
    prs = get_prs_assigned_but_not_authored(REPO_OWNER, REPO_NAME, ASSIGNEE)

    output = {
        "repository": f"{REPO_OWNER}/{REPO_NAME}",
        "assignee": ASSIGNEE,
        "open_issues_assigned_to_assignee": {
            "count": len(issues),
            "items": [format_issue(i) for i in issues],
        },
        "open_prs_assigned_to_assignee_authored_by_others": {
            "count": len(prs),
            "items": [format_pr(p) for p in prs],
        },
    }

    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
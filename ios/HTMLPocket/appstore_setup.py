"""Prepares App Store Connect for an upload, using only the API key.

Registers the bundle ID if it is new, works out the team ID from it, and checks that the
app record exists (Apple has no API to create one). Prints TEAM_ID=... for the workflow.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import jwt

API = "https://api.appstoreconnect.apple.com/v1"
BUNDLE_ID = os.environ["BUNDLE_ID"]


def call(method, path, body=None):
    now = int(time.time())
    token = jwt.encode(
        {"iss": os.environ["ASC_ISSUER_ID"].strip(), "iat": now, "exp": now + 600, "aud": "appstoreconnect-v1"},
        os.environ["ASC_KEY_P8"].strip() + "\n", algorithm="ES256",
        headers={"kid": os.environ["ASC_KEY_ID"].strip()})
    request = urllib.request.Request(
        API + path, method=method, data=json.dumps(body).encode() if body else None,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.load(response)["data"]
    except urllib.error.HTTPError as error:
        try:
            details = "; ".join(e.get("detail") or e.get("title", "") for e in json.load(error)["errors"])
        except (ValueError, KeyError):
            details = error.reason
        sys.exit(f"::error::App Store Connect {error.code} on {method} {path.split('?')[0]}: {details}")


def exact(kind, field, attribute):
    """The filters also match longer IDs, so compare the whole value."""
    query = urllib.parse.urlencode({f"filter[{field}]": BUNDLE_ID, "limit": 200})
    return next((x for x in call("GET", f"/{kind}?{query}") if x["attributes"][attribute] == BUNDLE_ID), None)


def main():
    bundle = exact("bundleIds", "identifier", "identifier")
    if bundle is None:
        bundle = call("POST", "/bundleIds", {"data": {"type": "bundleIds", "attributes": {
            "identifier": BUNDLE_ID, "name": "HTML Pocket", "platform": "IOS"}}})
        print(f"Registered bundle ID {BUNDLE_ID}", file=sys.stderr)
    team = os.environ.get("TEAM_ID") or bundle["attributes"].get("seedId")
    if not team:
        sys.exit("::error::Could not find the team ID. Set the APPLE_TEAM_ID variable.")
    if exact("apps", "bundleId", "bundleId") is None:
        sys.exit(f"::error::Bundle ID {BUNDLE_ID} is ready, but the app does not exist yet. "
                 "Create it in App Store Connect (Apps, +, New App), then run this again.")
    print(f"TEAM_ID={team}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
import csv
import json
import re
import requests
import time
from typing import List, Tuple, Dict


def load_channels(csv_path: str) -> List[Tuple[str, str]]:
    """Load channel IDs and titles from CSV file."""
    channels = []
    with open(csv_path, 'r', encoding='utf-8') as f:
        csv_reader = csv.reader(f)
        next(csv_reader)  # Skip header row
        for row in csv_reader:
            if row and row[0]:
                channel_id = row[0].strip()
                channel_title = row[2].strip() if len(row) > 2 else channel_id
                if channel_id:
                    channels.append((channel_id, channel_title))
    return channels


def parse_curl_headers(curl_content: str) -> Dict[str, str]:
    """Extract headers from curl command."""
    headers = {}
    header_pattern = r"-H '([^:]+):\s*([^']+)'"
    for match in re.finditer(header_pattern, curl_content):
        header_name = match.group(1).strip()
        header_value = match.group(2).strip()
        # Skip headers that requests adds automatically
        if header_name.lower() not in ['content-length', 'host', 'connection']:
            headers[header_name] = header_value
    return headers


def parse_curl_cookies(curl_content: str) -> Dict[str, str]:
    """Extract cookies from curl command."""
    cookies = {}
    cookie_match = re.search(r"-b '([^']+)'", curl_content)
    if cookie_match:
        cookie_string = cookie_match.group(1)
        for cookie in cookie_string.split('; '):
            if '=' in cookie:
                key, value = cookie.split('=', 1)
                cookies[key] = value
    return cookies


def parse_curl_payload(curl_content: str) -> dict:
    """Extract JSON payload from curl command."""
    data_match = re.search(r"--data-raw '({.*})'", curl_content, re.DOTALL)
    if data_match:
        return json.loads(data_match.group(1))
    return None


def load_curl_template(template_path: str) -> Tuple[Dict, Dict, dict]:
    """Load and parse curl template file."""
    print(f"Reading {template_path}...")
    with open(template_path, 'r') as f:
        curl_content = f.read()

    headers = parse_curl_headers(curl_content)
    cookies = parse_curl_cookies(curl_content)
    payload = parse_curl_payload(curl_content)

    if not payload:
        print(f"✗ Error: Could not find --data-raw in {template_path}")
        exit(1)

    print("✓ Successfully parsed curl template")
    return headers, cookies, payload


def check_response_error(response_data: dict) -> Tuple[bool, str]:
    """Check if response contains an error. Returns (has_error, error_message)."""
    # Check if logged out
    is_logged_out = response_data.get('responseContext', {}) \
        .get('mainAppWebResponseContext', {}) \
        .get('loggedOut', False)

    if is_logged_out:
        return True, "Session expired"

    # Check for error popup in actions
    actions = response_data.get("actions", [])
    for action in actions:
        if "openPopupAction" in action:
            popup = action.get("openPopupAction", {}).get("popup", {})
            if "modalWithTitleAndButtonRenderer" in popup:
                modal = popup["modalWithTitleAndButtonRenderer"]
                content_runs = modal.get("content", {}).get("runs", [])
                if content_runs:
                    content = content_runs[0].get("text", "")
                    if any(keyword in content.lower() for keyword in ["hết hạn", "expired", "đăng nhập"]):
                        return True, "Session expired"

    return False, ""


# Load channels
channels = load_channels('subscriptions.csv')
print(f"Found {len(channels)} channels to subscribe to")

# Load curl template
headers_dict, cookies_dict, original_payload = load_curl_template(
    'curl_template.txt')

# Subscribe to channels directly via API
print("\n" + "="*60)
print("Starting subscription process...")
print("="*60 + "\n")

api_url = "https://www.youtube.com/youtubei/v1/subscription/subscribe?prettyPrint=false"
success_count = 0
failed_count = 0
failed_channels = []  # List of tuples: (channel_id, channel_title, reason)

for idx, (channel_id, channel_title) in enumerate(channels, 1):
    print(f"[{idx}/{len(channels)}] Subscribing to: {channel_title}", end=" ... ")

    # Create payload with current channel
    data_payload = json.loads(json.dumps(original_payload))
    data_payload["channelIds"] = [channel_id]

    try:
        response = requests.post(
            api_url,
            headers=headers_dict,
            cookies=cookies_dict,
            json=data_payload,
            timeout=10
        )

        if response.status_code == 200:
            response_data = response.json()
            has_error, error_message = check_response_error(response_data)

            if has_error:
                print(f"❌ FAILED ({error_message})")
                failed_count += 1
                failed_channels.append(
                    (channel_id, channel_title, error_message))
                # Break loop if session expired
                if "expired" in error_message.lower():
                    break
            else:
                print("✅ SUCCESS")
                success_count += 1
        else:
            error_msg = f"HTTP {response.status_code}"
            print(f"❌ FAILED ({error_msg})")
            failed_count += 1
            failed_channels.append((channel_id, channel_title, error_msg))

    except requests.exceptions.Timeout:
        print("❌ FAILED (Timeout)")
        failed_count += 1
        failed_channels.append((channel_id, channel_title, "Timeout"))
    except Exception as e:
        error_msg = str(e)
        print(f"❌ FAILED ({error_msg})")
        failed_count += 1
        failed_channels.append((channel_id, channel_title, error_msg))

    # Wait between requests to avoid rate limiting
    if idx < len(channels):
        time.sleep(1)

# Print summary
print("\n" + "="*60)
print("SUBSCRIPTION SUMMARY")
print("="*60)
print(f"Total channels:  {len(channels)}")
print(f"Successful:      {success_count} ✅")
print(f"Failed:          {failed_count} ❌")
print("="*60)

# Show failed channels if any
if failed_channels:
    print("\n❌ Failed Channels:")
    for channel_id, channel_title, reason in failed_channels:
        print(f"  • {channel_title} ({channel_id}): {reason}")

    # Check if session expired
    if any("expired" in reason.lower() for _, _, reason in failed_channels):
        print("\n⚠️  SESSION EXPIRED!")
        print("   Please update curl_template.txt with a fresh cURL command.")
        print("   Follow the instructions in README.md (Step 2) to recapture.")

print("\n✨ Done!")

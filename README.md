# YouTube Subscription Transfer

Transfer YouTube subscriptions between accounts using Google Takeout.

## Quick Start

**Requirements:** Python 3.6+, `pip install requests`

### 1. Export Subscriptions (Source Account)

1. Go to [Google Takeout](https://takeout.google.com/) → Create new export -> Deselect all → Select only "YouTube and YouTube Music" → Next step → Create export
2. Download, unzip, and find `subscriptions.csv` of `đăng ký.csv` and paste all to **`subscriptions.csv`**

### 2. Capture Authentication (Target Account)

1. Sign in to your target account on YouTube
2. Open any channel that you still not subscribed yet → Open DevTools (`F12`) → Network tab
3. Click "Subscribe" button
4. Find `subscribe?prettyPrint=false` request → Right-click → Copy as cURL (bash)
5. Paste into **`curl_template.txt`**

### 3. Run Script

```bash
python3 transfer_youtube_subscription.py
```

## Important

-   **Never share `curl_template.txt`** - contains your auth tokens
-   Sessions expire after a few hours - recapture if errors occur
-   Script waits 1s between requests (~2min per 100 subscriptions)

## Troubleshooting

-   **"Could not find --data-raw"**: Copy the entire cURL command
-   **"Session expired"**: Recapture fresh cURL (repeat step 2)
-   **HTTP 429**: Rate limited, wait and retry

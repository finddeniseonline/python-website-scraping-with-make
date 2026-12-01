# Python scripts for website scraping using Make automation

**Created by 5D Concept Solutions**

![Cover](assets/scraping-cover.jpg)

## Welcome to website scraping

Trace a destination to the page where you found it.

![Matching book and laptop](assets/book-and-laptop.png)

## Contents

- Prepare your spreadsheet
- 1   Read one starting row
- 2   Fetch the page HTML
- 3   Extract candidate URLs
- 4   Filter out assets
- 5   Write and verify a row
- 6   Follow one page deeper
- Run the CSV crawler
- Preview the Sheets crawler
- Connect and run Google Sheets
- Check results and find help

![Setup path](assets/setup-path.png)

![Set it up](assets/scraping-divider.jpg)

## Prepare your spreadsheet
A link inventory answers two questions: which page contained a link, and where did that link point? Use a directory you maintain or have permission to crawl.
| Field or example | Value |
|---|---|
| Sheet1 • A1 | Link |
| Sheet1 • A2 | https://garden.example/directory |
| data • A1 | Scraping Starting Point |
| data • B1 | Link |

1. Create a Google spreadsheet named websites. Rename the first tab Sheet1 and add a second tab named data. Enter the headers shown above.

2. The garden.example addresses throughout this guide are fictional. Replace the starting address with a real HTTPS page you can fetch and review. Pick a page with a visible link whose address you already know.

3. In Make, create a scenario. A module performs one action. Mapping means choosing a value from an earlier module. A bundle is one item passed along the route.

**Check your result**  Open the starting page and write down one destination to look for in column B after the test.

## 1   Read one starting row

![Step 1](assets/make-step-1.png)

Google Sheets → Search Rows supplies the URL for the first request. Start with one populated row so you can follow its result.

**Sheet1 / A2 → Search Rows → Starting URL**

| Field or example | Value |
|---|---|
| Connection | Your Google account |
| Spreadsheet / sheet | websites  /  Sheet1 |
| Table contains headers | Yes |
| Column range / limit | A:A (or a range containing A)  /  1 |

1. On the empty scenario canvas, select the plus button. Search for Google Sheets, choose Search Rows, and connect the account that can open websites.

2. Select the spreadsheet and tab. Choose a range containing Link and limit the first test to one row. Save the module and use Run once to load a sample bundle.

**Check your result**  Open the result bubble above Search Rows. Its Link value should equal the address in A2. If the field name is missing, check A1 and refresh the module’s fields.

## 2   Fetch the page HTML

![Step 2](assets/make-step-2.png)

HTTP → Make a request retrieves the page so the next module can inspect the text a web server returned.

**Starting URL → GET → Page HTML**

| Field or example | Value |
|---|---|
| Authentication | No authentication for a public page |
| Method | GET |
| URL | Map Search Rows → Link |
| Header in the tutorial | User-Agent  →  Mozilla/5.0 |

1. Add HTTP after Search Rows. Select Make a request and choose GET. Click in URL and choose the Link token from the preceding module. Leave the request body empty.

2. Save and run once. Open the HTTP result bubble and inspect the status and response body. Look for the known destination inside the returned HTML.

**Check your result**  A successful response contains HTML for the expected page. If access is denied, use an approved source. A page assembled by JavaScript can have fewer links in its HTML than you see in the browser.

## 3   Extract candidate URLs

![Step 3](assets/make-step-3.png)

Text Parser → Match Elements looks for full HTTP addresses in the response text. Each match becomes a candidate for the inventory.

**Page HTML → Match Elements → URL matches**

| Field or example | Value |
|---|---|
| Pattern | HTTP address |
| Full addresses | Yes |
| Text | Map the HTTP response body |
| Example match | https://garden.example/herbs |

1. Add Text Parser after HTTP and select Match Elements. Choose the HTTP address pattern and enable full addresses if the module presents that option.

2. Map the field containing the HTML (often Body or Data). If the input needs text conversion, wrap the mapped value with toString() in the function editor.

3. Run once and open the parser output. Find the match value that contains the destination URL. You will map that field in the next steps.

**Check your result**  An absolute address such as https://garden.example/herbs can match. A relative href such as /herbs lacks the full address this pattern expects. The Python scripts resolve relative links.

## 4   Filter out assets

![Step 4](assets/make-step-4.png)

Place a filter on the connection between the parser and the Google Sheets output module. It decides which matches get written.

**URL matches → Asset filter → Page URLs**

| Field or example | Value |
|---|---|
| Candidate | https://garden.example/herbs  →  keep |
| Stylesheet | https://garden.example/site.css  →  drop |
| Script | https://garden.example/app.js  →  drop |

1. Add Google Sheets → Add a Row after the parser. Click the connection between them to set up a filter. Name it Keep page links.

2. Select the parser’s matched URL. Add Does not contain .js and Does not contain .css as two conditions joined with AND. Add similar exclusions for the image extensions you want to omit.

3. Save the filter. These simple substring tests can also exclude a page with .js or .css elsewhere in its URL. Review a small sample before expanding the run.

**Check your result**  Compare a passing page URL and an excluded asset in the execution details. If you see no passing matches, inspect the parser output and the filter’s selected field.

## 5   Write and verify a row

![Step 5](assets/make-step-5.png)

Google Sheets → Add a Row pairs each accepted destination with the page that produced it.

**Source + match → Add a Row → data / A + B**

| Field or example | Value |
|---|---|
| Spreadsheet / sheet | websites  /  data |
| Scraping Starting Point | Search Rows → Link |
| Link | Text Parser → matched URL |
| Example row | …/directory   \|   …/herbs |

1. Open Add a Row. Select your Google connection, websites and data. Map the two columns as shown. Save the scenario.

2. Choose Run once and open data. Compare the new row with the known link you recorded before the run. Column A should show the starting page, and B should show the destination.

**Check your result**  If A and B are identical on every row, check that B uses the parser match. Add a Row appends results, so repeating a test can create duplicate rows.

## 6   Follow one page deeper

![Step 6](assets/make-step-6.png)

Extend the scenario by one pass. The destination from the first pass becomes the source for the next set of rows.

**Matched page → Second pass → Deeper links**

| Field or example | Value |
|---|---|
| First row | …/directory   →   …/herbs |
| Second HTTP request | GET https://garden.example/herbs |
| Second parser match | https://garden.example/herbs/mint |
| Second output row | …/herbs   →   …/herbs/mint |

1. After the first Add a Row, add another HTTP → Make a request. Map its URL from the first parser’s match. On the incoming connection, restrict the test to one known permitted page by matching its exact URL.

2. Add another Match Elements module using the second HTTP body. Apply the asset filter again before a second Add a Row. For column A use the URL fetched by the second request. For B use the second parser’s match.

3. Run once and inspect both rows. Expand the follow-up filter only to approved pages after the test succeeds. Each extra fetched page can yield many additional rows.

**Check your result**  The second row should point back to the subpage that actually contains the new link. This scenario goes one level deeper. The Python versions maintain a queue for a larger internal crawl.

## Run the CSV crawler
Use link_crawler.py to build a local inventory from one starting address. On a Mac, place both scripts in a folder and open Terminal there.
| Field or example | Value |
|---|---|
| Install • one line at a time | python3 -m venv .venv<br>source .venv/bin/activate<br>python -m pip install requests beautifulsoup4 |
| First run | python link_crawler.py https://example.com<br>  -o links.csv --max-pages 5 --delay 1 |

1. Replace the example URL with your permitted page. Enter the first-run command on one line. Open links.csv in the same folder. An existing output file with that name is overwritten.

2. Read source_page, link and type. The script resolves relative URLs, removes fragments and deduplicates each source/destination pair. It queues internal destinations and records both internal and external links.

3. The defaults are 500 pages and a 0.5-second delay. The supplied script accepts --external and --include-assets, but neither switch changes its behavior. Its file-extension filter stays active.

**Check your result**  Find one internal link in the CSV and confirm the source page contains it. A total count alone does not verify that the expected links were found.

**Copy the command**
```bash
python link_crawler.py https://example.com -o links.csv --max-pages 5 --delay 1
```

## Preview the Sheets crawler
Run sheets_crawler.py in the same Python environment. Dry-run mode uses a URL supplied in Terminal and prints the inventory before you connect Google Sheets.
| Field or example | Value |
|---|---|
| Preview • enter on one line | python sheets_crawler.py --dry-run<br>  --sheet-id https://example.com<br>  --max-pages 5 --delay 1 |
| Optional local copy | Append --csv-backup preview.csv |
| Output example | …/directory  →  …/herbs  [internal] |

1. Replace the example URL with the same page used for your CSV test. In dry-run mode, --sheet-id accepts a website URL. In live mode, that argument takes a spreadsheet ID.

2. Read up to 50 preview rows and the final total. A zero count can reflect an inaccessible page, filters or missing links in the HTML. Check the earlier messages for request errors.

**Check your result**  Compare the example link across the CSV and Terminal output. A successful dry run checks collection only. The next step tests access to your spreadsheet.

**Copy the command**
```bash
python sheets_crawler.py --dry-run --sheet-id https://example.com --max-pages 5 --delay 1
```

## Connect and run Google Sheets
Use a dedicated spreadsheet or output tab for this first live run. The script clears the destination tab before writing the latest results.
| Field or example | Value |
|---|---|
| Install the Sheets client | python -m pip install gspread |
| Live run • enter on one line | python sheets_crawler.py --sheet-id YOUR_SHEET_ID<br>  --key-file /path/to/service_account.json<br>  --max-pages 5 --delay 1 --csv-backup links.csv |
| Result headers | Scraping Starting Point  \|  Link  \|  Type |

1. In Google Cloud Console, create or select a project. Enable the Google Sheets API and Google Drive API. Create a service account and download its JSON key if your account permits key creation. Keep the key outside the GitHub repository.

2. Open websites and share it as Editor with the client_email from the JSON. Put one seed per row under the header in column A of Sheet1. Copy the spreadsheet ID from between /d/ and /edit in its URL.

3. Substitute the ID and key path in the command. Quote paths containing spaces. Use --seed-tab or --data-tab for alternate tab names. The default page limit is 100 per starting site.

**Check your result**  Confirm data contains the three headers and the expected source/destination pair. The source is the page that contained the link. Compare with the CSV backup. If access fails, check the shared email, key path and spreadsheet ID.

**Copy the command**
```bash
python sheets_crawler.py --sheet-id YOUR_SHEET_ID --key-file /path/to/service_account.json --max-pages 5 --delay 1 --csv-backup links.csv
```

## Check results and find help
Use these checks when the run finishes without the rows you expected.
| Field or example | Value |
|---|---|
| Empty Make output | Inspect Search Rows, HTTP, parser and filter outputs in order. |
| Unexpected duplicates | Make appends on each run. Python deduplicates by source and destination within a crawl. |
| No links on a visible page | Compare the response HTML with the links in your browser. |
| Sheet access error | Verify the service account has Editor access to this spreadsheet. |

1. Tutorial: Jake Dawson, How To Scrape ANY Website Links (100% Automated), January 19, 2025. https://www.youtube.com/watch?v=OKY4DXSRVJQ

2. Make reference: https://apps.make.com/google-sheets-modules and https://apps.make.com/http

3. The supplied Genspark account reported 1,843 links from 15 python.org pages for the CSV version and 705 links from eight pages for the Sheets dry run. These are historical examples; website contents and counts change.

**Check your result**  Use one known source/destination pair as your acceptance check. Verify a live Sheets write in your own test spreadsheet.


## Workflow flowchart

![Follow one link](assets/workflow.png)

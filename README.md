# ClassComm

A website for primary school computer science clubs. An educator creates a room, children join
with a code and send ideas, and the educator sees a live AI summary. Nobody needs a login.

- `docs/`: the website (HTML, CSS and Vue), hosted on GitHub Pages
- `backend/`: the Python API (FastAPI), hosted on Render
- Model: `openai/gpt-oss-20b`, hosted by Groq

## Run it on your computer

Create a free key at <https://console.groq.com/keys>, then start the API:

```sh
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
export GROQ_API_KEY="your-groq-key"
uvicorn app.main:app --reload
```

In a second terminal, start the website and open <http://localhost:5500>:

```sh
python3 -m http.server 5500 --directory docs
```

Run the tests from `backend/` with `pytest`.

## Send ideas to Claude

1. In the educator's room, approve or deny each summary. Approved text stays as you approved it, even
   if the AI later rewrites the summaries.
2. Choose **Preview prompt**, then **Edit** if you want to change it.
3. Choose **Send to Claude**. This copies the prompt, because the Claude extension has no public way
   to receive prompts from a website.
4. Open the Claude extension in your browser, paste the prompt and press Enter.

## Put it online

1. Push this folder to a GitHub repository.
2. In Render, choose **New > Blueprint** and select the repository. Set `GROQ_API_KEY`, and set
   `ALLOWED_ORIGIN` to `https://YOUR-USERNAME.github.io` (no repository name or final slash).
3. Put your Render address in `docs/js/config.js` and push the change.
4. In the GitHub repository, open **Settings > Pages** and deploy from your main branch, `/docs` folder.

Never put the Groq key in `docs/` or commit it: everything in `docs/` is public.

## Before using it with children

- Turn on **Zero Data Retention** in Groq's [data controls](https://console.groq.com/settings/data-controls).
- Ask the school which privacy rules and parental consent apply. Groq makes you responsible for this.
- Tell children not to write personal details. Ideas are sent to Groq as written, without filtering.
- Read AI summaries critically, and check the screen before projecting it.

## Limits

- Groq's documentation lists 100 requests a day for this model. All rooms share one request every
  45 seconds, so that covers about 75 minutes of constant activity. Check your account's
  [limits](https://console.groq.com/settings/limits).
- Render's free server sleeps after 15 minutes without use. Open the site a minute before class.
- Rooms exist only in memory. They disappear when closed, after two unused hours, or when the
  server restarts.
- The summary of the past 5 minutes refreshes when a new idea arrives, and clears once all of its
  ideas are older than 5 minutes.
- Very busy rooms summarize only the newest 12,000 characters of ideas.

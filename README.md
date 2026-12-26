# ClassComm

A website for primary school computer science clubs. An educator creates a room, children join
with a code and send ideas, and the educator sees a live AI summary. Nobody needs a login.

- `docs/`: the website (HTML, CSS and Vue), hosted on GitHub Pages
- `backend/`: the Python API (FastAPI), hosted on Render
- Model: `openai/gpt-oss-20b`, hosted by Groq

## Run it on your computer

You need Python 3.13 or newer and a free Groq key from <https://console.groq.com/keys>.

Follow the steps for your system: **Windows** commands are for PowerShell, **macOS and Linux**
commands are for the Terminal.

### First-time setup

From the project folder, install the API.

**Windows**

```powershell
cd backend
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
```

**macOS and Linux**

```sh
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

On Debian or Ubuntu, if the `venv` command fails, run `sudo apt install python3-venv` and try again.

Then, on any system, create a file named `backend/.env` containing your key:

```sh
GROQ_API_KEY="your-groq-key"
```

Git ignores this file, so the key stays on your computer. Never put the real key in this README.

### Start the app

You need two terminals, both opened in the project folder.

**Terminal 1: the API**

Windows:

```powershell
cd backend
Get-Content .env | ForEach-Object { if ($_ -match '^(\w+)="?([^"]*)"?$') { Set-Item "env:$($Matches[1])" $Matches[2] } }
.venv\Scripts\python -m uvicorn app.main:app --reload
```

macOS and Linux:

```sh
cd backend
source .venv/bin/activate
set -a; source .env; set +a
uvicorn app.main:app --reload
```

The `Get-Content` line (Windows) or `set -a` line (macOS and Linux) loads the key from `.env`. Run it
in each new terminal before starting the API, because the app does not read `.env` by itself.

**Terminal 2: the website**

Windows:

```powershell
py -m http.server 5500 --directory docs
```

macOS and Linux:

```sh
python3 -m http.server 5500 --directory docs
```

Open <http://localhost:5500>. To stop the app, press `Ctrl+C` in both terminals.

### Run the tests

Windows:

```powershell
cd backend
.venv\Scripts\python -m pytest
```

macOS and Linux:

```sh
cd backend
source .venv/bin/activate
pytest
```

### If something goes wrong

- **"The server has no GROQ_API_KEY."** Stop the API, run the line that loads the key (`Get-Content` on
  Windows, `set -a` on macOS and Linux), and start it again.
- **Windows does not recognize `py`.** Install Python from <https://www.python.org/downloads/>, then
  open a new terminal. If it is already installed, try `python` instead of `py`.
- **The website cannot reach the API.** Check that <http://localhost:8000/health> shows
  `{"status":"ok"}`, and open the website with `localhost`, not `127.0.0.1`.
- **"Address already in use."** The app is probably still running in another terminal. Stop it there.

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

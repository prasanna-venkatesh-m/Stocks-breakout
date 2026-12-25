# NSE Breakout Scanner: Running Guide

This guide is for beginners. It explains how to start the application that is already in this project.

## Important: which version is in this folder

The checked-in backend currently uses **Fyers market-data code**. OpenChart is in the Python requirements, but it is not yet the active scanner/provider in the checked-in backend. Google Drive and Telegram code exist, but they are optional and this guide does not require you to create or configure either service.

For live NSE scanner data, the current backend expects Fyers credentials and an access token. You do not need to configure Google credentials just to run or download Excel.

## 1. Required software

Install these programs if they are not already installed:

1. **Python 3.10 or newer** (the project setup script checks for 3.10+).
2. **Node.js 18 or newer**, including npm.
3. **Visual Studio Code**.
4. **PowerShell** (included with Windows).

Check Python:

```powershell
python --version
```

Check Node.js and npm:

```powershell
node --version
npm --version
```

If a command says “not recognized”, install that program and reopen VS Code before trying again.

## 2. Open the project in VS Code

1. Open Visual Studio Code.
2. Choose **File → Open Folder**.
3. Select the `Stocks-breakout` project folder.
4. Open a terminal in VS Code: **Terminal → New Terminal**.

The project should contain:

```text
Stocks-breakout\
  HOW_TO_RUN.md
  start.ps1
  setup.ps1
  backend\
  frontend\
```

The rest of this guide uses this project folder as the starting point.

## 3. Configure only the environment files you need

### Backend `.env`

Open a **PowerShell terminal** and go to the project root:

```powershell
cd "D:\Projects\Personal Projects\Stocks-breakout"
```

Create the backend environment file if it does not exist:

```powershell
Copy-Item ".\backend\.env.example" ".\backend\.env"
```

Do this only if `.env` does not already exist. To check:

```powershell
Test-Path ".\backend\.env"
```

Open the file:

```powershell
code ".\backend\.env"
```

For the scanner's existing Fyers market-data code, set:

```env
FYERS_CLIENT_ID=your_actual_client_id
FYERS_SECRET_KEY=your_actual_secret_key
FYERS_REDIRECT_URI=http://localhost:8000/api/auth/fyers/callback
FYERS_ACCESS_TOKEN=
```

- `FYERS_CLIENT_ID` and `FYERS_SECRET_KEY` are needed to create the Fyers authorization URL.
- `FYERS_ACCESS_TOKEN` is normally filled automatically after successful Fyers OAuth.
- If you have no Fyers credentials, the backend can still start, but NSE market data/scanning cannot connect.
- Do not put real secrets in email, screenshots, or source-control commits.

For the installed project, Telegram and Google Drive are optional. Leave these blank or unchanged unless you have intentionally configured those integrations:

```env
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=
GOOGLE_CREDENTIALS_PATH=credentials.json
GOOGLE_TOKEN_PATH=token.json
```

You do not need to create Google credentials, put files in Google Drive, or enable Google APIs for basic local startup/download.

The database setting can remain:

```env
DATABASE_URL=sqlite:///./nse_scanner.db
LOG_LEVEL=INFO
ENABLE_BUY_NOTIFICATIONS=true
ENABLE_SELL_NOTIFICATIONS=true
VOLUME_CONFIRMATION_MULTIPLIER=1.5
NOTIFICATION_THRESHOLD_PERCENT=0.0
```

### Frontend `.env.local`

From the project root:

```powershell
Copy-Item ".\frontend\.env.local.example" ".\frontend\.env.local"
code ".\frontend\.env.local"
```

The expected value is:

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

The Next.js configuration uses `/api` and rewrites it to `http://localhost:8000`; keep this frontend setting unless the backend address changes.

## 4. Install backend dependencies

Open a **PowerShell terminal in VS Code** and change to the backend folder:

```powershell
cd "D:\Projects\Personal Projects\Stocks-breakout\backend"
```

Create the virtual environment:

```powershell
python -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks the activation script, run this once in the current PowerShell window:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Upgrade pip and install the requirements:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

The project requirements do not include `fyers-apiv3` directly. Because the current scanner is Fyers-based, install it separately:

```powershell
python -m pip install "fyers-apiv3" --no-deps
```

Keep this terminal open or activate the environment again later.

## 5. Install frontend dependencies

Open another **PowerShell terminal in VS Code** and change to the frontend folder:

```powershell
cd "D:\Projects\Personal Projects\Stocks-breakout\frontend"
npm install
```

Use `npm install` again if `frontend\node_modules` is missing or packages were updated.

## 6. Start the backend

In the terminal for `backend`, activate the environment if needed:

```powershell
cd "D:\Projects\Personal Projects\Stocks-breakout\backend"
.\.venv\Scripts\Activate.ps1
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Leave this terminal running.

Useful URLs:

- API root: http://localhost:8000/
- Health check: http://localhost:8000/health
- Interactive API documentation: http://localhost:8000/docs

The health response should contain `"status":"ok"`.

## 7. Start the frontend

Open another **PowerShell terminal** and change to the frontend folder:

```powershell
cd "D:\Projects\Personal Projects\Stocks-breakout\frontend"
npm run dev
```

Leave this terminal running.

## 8. Open the application

Open a browser and go to:

http://localhost:3000

For API documentation, open:

http://localhost:8000/docs

## 9. Check whether NSE data is connected

Open:

http://localhost:8000/api/settings

Look for `fyers_connected`.

- `true`: the backend has an access token recorded in settings or `.env`.
- `false`: configure Fyers credentials and complete authorization.

Backend startup alone does not prove that NSE market data is connected.

### Fyers authorization

After setting `FYERS_CLIENT_ID` and `FYERS_SECRET_KEY`, restart the backend so Pydantic reads the values. Open:

http://localhost:8000/api/auth/fyers/url

The response is JSON containing `auth_url`. Copy that URL into the browser address bar and complete the Fyers login flow. The configured redirect is:

http://localhost:8000/api/auth/fyers/callback

The callback stores the access token in the database and attempts to update `backend/.env`. Fyers access tokens can expire and may need to be renewed using this flow.

The dashboard's Fyers Settings control is based on settings fields that are not fully aligned with every backend response in this checked-in version, so the direct `/api/auth/fyers/url` method above is the reliable guide for authorization.

To test backend connectivity without market data:

http://localhost:8000/health

If `fyers_connected` is false or market calls fail, the project should not be interpreted as having a connected NSE live feed.

## 10. Easy startup with `start.ps1`

After first-time setup, from a **PowerShell terminal in the project root**:

```powershell
cd "D:\Projects\Personal Projects\Stocks-breakout"
.\start.ps1
```

If PowerShell blocks the script:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\start.ps1
```

The script checks `backend\.env` and required installations, then opens separate backend and frontend terminal windows. It creates `frontend\.env.local` from the example if it is missing.

If it tells you that a virtual environment or `node_modules` is missing, return to sections 4 and 5 and perform those installations.

## 11. Use the dashboard and scanner

Typical pages:

- **Dashboard/main page**: summary counts and scanner status.
- **Scanner page**: stock rows and filters.
- **Settings page**: application options.

The scanner and scheduled jobs depend on Fyers configuration and the normal market schedule. Without a valid market-data connection, do not expect fresh prices or signals.

To load the stock universe manually, use Swagger at http://localhost:8000/docs or run:

```powershell
Invoke-RestMethod -Method Post -Uri "http://localhost:8000/api/trigger/stock-universe"
```

The trigger endpoint is also available from Swagger.

## 12. Excel files

The current backend has **no `backend/data/daily/` Excel save folder**. It generates Excel files on request:

- Today's file: http://localhost:8000/api/download/today
- A date: replace `{date}` in `http://localhost:8000/api/download/{date}`

Example:

```text
http://localhost:8000/api/download/2026-12-24
```

The dashboard's download button requests today's Excel and the browser normally saves it in the Windows **Downloads** folder. The exact downloaded filename is `NSE_YYYY-MM-DD.xlsx`.

Google Drive saving is separate optional code. It is not needed for local startup or download. This guide does not ask you to configure Google Drive.

SQLite is stored by default in `backend/nse_scanner.db` when the backend is started from the backend folder.

## 13. Stop and restart

### Stop

- In each backend/frontend terminal, press **Ctrl+C**.
- Or close the backend and frontend terminal windows opened by `start.ps1`.

### Restart

Daily:

```powershell
cd "D:\Projects\Personal Projects\Stocks-breakout"
.\start.ps1
```

Or start the two servers in separate terminals using sections 6 and 7.

## 14. Common errors

### `python` or `npm` is not recognized

- Install Python or Node.js.
- Close and reopen VS Code.
- Reopen the terminal.
- Confirm `python --version` and `npm --version`.

### PowerShell cannot run `Activate.ps1`

Run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

You must be inside `backend` before running this.

### PowerShell cannot run `start.ps1`

Run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\start.ps1
```

### `backend\.env not found`

From the project root:

```powershell
Copy-Item ".\backend\.env.example" ".\backend\.env"
```

### `frontend\node_modules not found`

From `frontend`:

```powershell
npm install
```

### Port 8000 or 3000 is already in use

Close the old backend/frontend terminal, or find and close the application using that port. Restart the project. Do not run two copies of the same server.

### Browser says page cannot be reached

Check that both backend and frontend terminals are still running. Verify:

- http://localhost:8000/health
- http://localhost:3000

### `fyers_connected` is false

Set Fyers values in `backend\.env`, restart backend, open `/api/auth/fyers/url`, and complete authorization.

### Excel says no scanner data

The selected date must have opening-range records. Stock universe and opening-range jobs also require the intended data connection and market/trading-day timing.

### Google Drive errors

Google Drive is optional. Basic local startup and Excel download do not require it. Do not create or configure Google credentials unless you intentionally want that optional integration.

## First-time setup checklist

- [ ] Python 3.10+ installed.
- [ ] Node.js 18+ and npm installed.
- [ ] Project opened in VS Code.
- [ ] `backend\.env` created.
- [ ] Fyers values configured if NSE market data is required.
- [ ] Backend virtual environment created.
- [ ] Backend requirements and `fyers-apiv3` installed.
- [ ] Frontend `.env.local` created.
- [ ] Frontend npm packages installed.
- [ ] Backend running on port 8000.
- [ ] Frontend running on port 3000.
- [ ] http://localhost:3000 opens successfully.
- [ ] http://localhost:8000/health reports `"status":"ok"`.
- [ ] `/api/settings` checked for Fyers connection.

## Daily startup checklist

- [ ] Open project root in VS Code.
- [ ] Run `.\start.ps1`, or start backend and frontend manually.
- [ ] Open http://localhost:3000.
- [ ] Check http://localhost:8000/health.
- [ ] Check `/api/settings` and renew Fyers authorization if needed.

## Daily shutdown checklist

- [ ] Download/confirm needed Excel output.
- [ ] Press Ctrl+C or close backend and frontend terminals.
- [ ] Confirm no old backend/frontend terminal is still running.

# STARTUP

## 1. Required Software

- Python 3.10 or newer
- Node.js 18 or newer
- VS Code

Check:

```powershell
python --version
node --version
npm --version
```

## 2. First-Time Setup

Open VS Code in the project root:

```powershell
cd "D:\Projects\Personal Projects\Stocks-breakout"
```

Create environment files:

```powershell
Copy-Item ".\backend\.env.example" ".\backend\.env"
Copy-Item ".\frontend\.env.local.example" ".\frontend\.env.local"
```

Backend setup:

```powershell
cd ".\backend"
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install "fyers-apiv3" --no-deps
```

Frontend setup:

```powershell
cd "..\frontend"
npm install
```

Edit `backend\.env` for required Fyers values if market data is used. Telegram and Google Drive are optional.

## 3. Start the Backend

Open a new **backend terminal**:

```powershell
cd "D:\Projects\Personal Projects\Stocks-breakout\backend"
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## 4. Start the Frontend

Open another **frontend terminal**:

```powershell
cd "D:\Projects\Personal Projects\Stocks-breakout\frontend"
npm run dev
```

## 5. Localhost URLs

- App: http://localhost:3000
- Backend: http://localhost:8000
- Backend health: http://localhost:8000/health
- API docs: http://localhost:8000/docs

## 6. Stop and Restart

Stop: press `Ctrl+C` in the backend and frontend terminals.

Restart both from the project root:

```powershell
cd "D:\Projects\Personal Projects\Stocks-breakout"
.\start.ps1
```

Or start the backend and frontend using sections 3 and 4.

## 7. Fix CSS Not Loading

Stop the frontend terminal with `Ctrl+C`. Remove the Next.js cache and restart:

```powershell
cd "D:\Projects\Personal Projects\Stocks-breakout\frontend"
Remove-Item ".next" -Recurse -Force -ErrorAction SilentlyContinue
npm run dev
```

If port 3000 is busy, find the process:

```powershell
Get-NetTCPConnection -LocalPort 3000 -State Listen | Select-Object OwningProcess
```

Stop the listed process ID, then restart:

```powershell
Stop-Process -Id <PID_FROM_OUTPUT> -Force
npm run dev
```

Hard-refresh the browser with `Ctrl+F5`.

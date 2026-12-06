param(
    [ValidateSet("seed", "test", "dev", "ingest")]
    [string]$Task = "dev"
)

$Python = ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) {
    $Python = "python3"
}

switch ($Task) {
    "seed" {
        & $Python -m backend.app.db.seed
        & $Python -m backend.app.kb.ingest
    }
    "ingest" {
        & $Python -m backend.app.kb.ingest
    }
    "test" {
        & $Python -m pytest backend/tests -v
    }
    "dev" {
        $backend = Start-Process -FilePath $Python -ArgumentList "-m", "uvicorn", "backend.app.main:app", "--reload", "--host", "0.0.0.0", "--port", "8000" -PassThru -NoNewWindow
        try {
            Push-Location frontend
            npm run dev -- --host 0.0.0.0 --port 5173
        } finally {
            Pop-Location
            if ($backend -and -not $backend.HasExited) {
                Stop-Process -Id $backend.Id -Force
            }
        }
    }
}

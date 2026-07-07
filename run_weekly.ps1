Write-Host "==================================================="
Write-Host "Project Health Reporting Agent - Weekly Batch Run"
Write-Host "==================================================="

# Check if Python is installed
if (-not (Get-Command "python" -ErrorAction SilentlyContinue)) {
    Write-Host "[ERROR] Python is not installed or not in PATH." -ForegroundColor Red
    Read-Host -Prompt "Press Enter to continue"
    exit 1
}

# Install dependencies
Write-Host "Installing dependencies..."
pip install -r requirements.txt | Out-Null
if ($LASTEXITCODE -ne 0) {
    Write-Host "[ERROR] Failed to install dependencies." -ForegroundColor Red
    Read-Host -Prompt "Press Enter to continue"
    exit 1
}

# Run agent
Write-Host "Running Agent..."
python -m agent.main weekly-all

Write-Host "`nDone. Weekly reports are in outputs\weekly\" -ForegroundColor Green
Read-Host -Prompt "Press Enter to exit"

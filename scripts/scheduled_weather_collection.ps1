# Scheduled Weather Data Collection Script for Windows
# This script is designed to be run by Task Scheduler
# It runs a single weather collection cycle and logs the results

# Get the directory where this script is located
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectDir = Split-Path -Parent $ScriptDir

# Change to project directory
Set-Location $ProjectDir

# Set up logging
$LogDir = Join-Path $ProjectDir "logs"
if (-not (Test-Path $LogDir)) {
    New-Item -ItemType Directory -Path $LogDir -Force | Out-Null
}
$LogFile = Join-Path $LogDir "weather_collection_$(Get-Date -Format 'yyyyMMdd').log"

# Function to log with timestamp
function Write-LogMessage {
    param([string]$Message)
    $Timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    "$Timestamp - $Message" | Out-File -FilePath $LogFile -Append -Encoding UTF8
}

Write-LogMessage "Starting scheduled weather data collection"

# Check if .env file exists
$EnvFile = Join-Path $ProjectDir ".env"
if (-not (Test-Path $EnvFile)) {
    Write-LogMessage "ERROR: .env file not found in $ProjectDir"
    exit 1
}

# Check if API key is set
$EnvContent = Get-Content $EnvFile -Raw
if (-not ($EnvContent -match "OPENWEATHER_API_KEY=")) {
    Write-LogMessage "ERROR: OPENWEATHER_API_KEY not found in .env file"
    exit 1
}

# Run the weather data collector
$WeatherScript = Join-Path $ProjectDir "scripts\weather_data_collector.py"
try {
    $Output = & python $WeatherScript 2>&1
    $Output | Out-File -FilePath $LogFile -Append -Encoding UTF8
    
    if ($LASTEXITCODE -eq 0) {
        Write-LogMessage "Weather data collection completed successfully"
    } else {
        Write-LogMessage "Weather data collection failed with exit code $LASTEXITCODE"
        exit 1
    }
} catch {
    Write-LogMessage "ERROR: Failed to run weather data collector: $($_.Exception.Message)"
    exit 1
}

# Optional: Clean up old log files (keep last 30 days)
try {
    $CutoffDate = (Get-Date).AddDays(-30)
    Get-ChildItem -Path $LogDir -Filter "weather_collection_*.log" | 
        Where-Object { $_.LastWriteTime -lt $CutoffDate } | 
        Remove-Item -Force
} catch {
    Write-LogMessage "Warning: Failed to clean up old log files: $($_.Exception.Message)"
}

Write-LogMessage "Scheduled weather data collection finished"
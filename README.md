# GQ GMC-800 Data Processor

This script processes CSV data exported from GQ GMC Data Viewer, sanitizes it, and outputs it in multiple formats for further analysis.

## Features

- **Data Sanitization**: Cleans and validates radiation detector data
- **Multiple Output Formats**: CSV, TSV, and PostgreSQL database upsert commands
- **Data Validation**: Validates timestamps and numeric values
- **Summary Statistics**: Provides statistical analysis of the processed data
- **Channel Data Processing**: Handles all 60 measurement channels from the GMC-800

## Requirements

- Python 3.6 or higher
- Standard library modules only (no external dependencies required)

## Usage

### Command Line Interface

```bash
# Process a single file and output all formats
python scripts/clean_data.py 20250930_16_31_43.csv

# Specify output directory
python scripts/clean_data.py 20250930_16_31_43.csv -o ./processed_data

# Export specific formats only
python scripts/clean_data.py 20250930_16_31_43.csv --csv --tsv
python scripts/clean_data.py 20250930_16_31_43.csv --postgresql

# Show summary statistics
python scripts/clean_data.py 20250930_16_31_43.csv --stats
```

### Available Options

- `-o, --output-dir`: Specify output directory (default: ./output)
- `--csv`: Export to CSV format
- `--tsv`: Export to TSV format  
- `--postgresql`: Export PostgreSQL upsert commands
- `--all`: Export to all formats (default if no specific format is specified)
- `--stats`: Show summary statistics

### Programmatic Usage

```python
from scripts.clean_data import GMCDataProcessor

# Initialize processor
processor = GMCDataProcessor()

# Load and process data
processor.load_csv_file("20250930_16_31_43.csv")

# Export to different formats
processor.export_to_csv("output/cleaned_data.csv")
processor.export_to_tsv("output/cleaned_data.tsv")
processor.export_to_postgresql("output/upsert_commands.sql")

# Get summary statistics
stats = processor.get_summary_stats()
print(f"Total records: {stats['total_records']}")
```

## Data Processing Features

### Input Data Cleaning

- **Header Parsing**: Extracts device and software information from CSV header
- **DateTime Validation**: Supports multiple datetime formats and validates timestamps
- **Numeric Sanitization**: Cleans and validates radiation measurements (µSv/h, CPM)
- **Channel Data**: Processes all 60 measurement channels (CPS values)
- **Error Handling**: Skips invalid rows and reports processing issues

### Output Formats

#### 1. CSV Format

- Clean, standardized column names
- Validated timestamps in ISO format
- Numeric values properly formatted
- Header comments with source information

#### 2. TSV Format

- Tab-separated values for easy import into analysis tools
- Same data structure as CSV but with tab delimiters
- Compatible with Excel, R, and other statistical software

#### 3. PostgreSQL Database

- Complete table schema generation
- Upsert commands for data insertion/updates
- Proper indexing on timestamp and measurement type
- Handles data type conversions and null values
- Conflict resolution for duplicate timestamps

### Data Structure

The processed data includes the following fields:

- `timestamp`: ISO formatted datetime
- `measurement_type`: Type of measurement (e.g., "Every Second")
- `usv_h`: Radiation level in microsieverts per hour
- `cpm`: Counts per minute
- `channel_1_cps` through `channel_60_cps`: Individual channel measurements
- `line_number`: Original line number from source file

## Database Schema

The PostgreSQL schema includes:

```sql
CREATE TABLE gmc_radiation_data (
    id SERIAL PRIMARY KEY,
    timestamp TIMESTAMP NOT NULL,
    measurement_type VARCHAR(50),
    usv_h DECIMAL(10,6),
    cpm INTEGER,
    channel_1_cps INTEGER,
    -- ... (channels 2-60)
    channel_60_cps INTEGER,
    line_number INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

## Example Output

### Summary Statistics

```text
Total records: 1324
Date range: 2025-09-29 18:29:00 to 2025-09-30 16:31:00
Measurement types: Every Second
Radiation (µSv/h): 0.006500 - 0.169000 (avg: 0.089234)
CPM: 1 - 26 (avg: 13.7)
```

### PostgreSQL Upsert Example

```sql
INSERT INTO gmc_radiation_data (timestamp, measurement_type, usv_h, cpm, ...)
VALUES ('2025-09-29 18:29:00', 'Every Second', 0.013000, 2, ...)
ON CONFLICT (timestamp, measurement_type) DO UPDATE SET
    usv_h = EXCLUDED.usv_h,
    cpm = EXCLUDED.cpm,
    updated_at = CURRENT_TIMESTAMP;
```

## Error Handling

The script includes comprehensive error handling:

- **File Validation**: Checks for file existence and readability
- **Data Validation**: Validates datetime formats and numeric values
- **Row Processing**: Skips malformed rows with detailed warnings
- **Output Validation**: Ensures output directories are writable

## Testing

Use the included test script to verify functionality:

```bash
python scripts/test_processor.py
```

This will process the sample data file and demonstrate all output formats.

## Notes

- The script automatically handles the GQ GMC Data Viewer CSV format with its header structure
- All 60 measurement channels are processed and included in outputs
- Timestamps are converted to UTC/ISO format for consistency
- The PostgreSQL upsert commands handle duplicate data gracefully
- Output files are created in UTF-8 encoding for international compatibility

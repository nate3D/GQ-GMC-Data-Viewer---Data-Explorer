#!/usr/bin/env python3
# pylint: disable=broad-except
"""
GQ GMC-800 Data Cleaner and Processor

This script processes CSV data exported from GQ GMC Data Viewer,
sanitizes it, and outputs in multiple formats:
- Clean CSV
- TSV (Tab-Separated Values)
- PostgreSQL database upsert commands

Author: Data Processing Script
Date: 2025-09-30
"""

import argparse
import csv
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
import re


class GMCDataProcessor:
    """Process and sanitize GQ GMC-800 radiation detector data."""

    def __init__(self):
        self.header_info = {}
        self.data_headers = []
        self.processed_data = []

    def parse_header_line(self, line: str) -> bool:
        """Parse the header line containing device info."""
        if line.startswith("GQ Electronics LLC"):
            parts = [part.strip() for part in line.split(",")]
            if len(parts) >= 3:
                self.header_info = {
                    "manufacturer": parts[0],
                    "software": parts[1],
                    "version": parts[2],
                }
                return True
        return False

    def parse_column_headers(self, line: str) -> List[str]:
        """Parse and clean column headers."""
        headers = [header.strip() for header in line.split(",")]
        # Remove empty trailing headers
        while headers and not headers[-1]:
            headers.pop()

        # Clean up header names
        cleaned_headers = []
        for header in headers:
            if header:
                # Convert channel numbers to more readable format
                if header.startswith("#") and header.endswith("(CPS)"):
                    channel_num = header[1:-5]  # Extract number between # and (CPS)
                    cleaned_headers.append(f"channel_{channel_num}_cps")
                else:
                    # Replace spaces with underscores and make lowercase
                    cleaned_header = (
                        header.lower().replace(" ", "_").replace("/", "_per_")
                    )
                    # Remove special characters except underscores
                    cleaned_header = re.sub(r"[^\w_]", "", cleaned_header)
                    cleaned_headers.append(cleaned_header)

        return cleaned_headers

    def validate_datetime(self, datetime_str: str) -> Optional[datetime]:
        """Validate and parse datetime string."""
        try:
            # Try common datetime formats
            formats = [
                "%Y-%m-%d %H:%M",
                "%Y-%m-%d %H:%M:%S",
                "%m/%d/%Y %H:%M",
                "%m/%d/%Y %H:%M:%S",
            ]

            for fmt in formats:
                try:
                    return datetime.strptime(datetime_str, fmt)
                except ValueError:
                    continue

            return None
        except Exception:
            return None

    def sanitize_numeric_value(self, value: str) -> Optional[float]:
        """Sanitize and convert numeric values."""
        if not value or value.strip() == "":
            return None

        try:
            # Remove any non-numeric characters except decimal point and minus
            cleaned = re.sub(r"[^\d.-]", "", value.strip())
            if cleaned:
                return float(cleaned)
            return None
        except (ValueError, TypeError):
            return None

    def process_data_row(self, row: List[str]) -> Optional[Dict]:
        """Process a single data row."""
        if len(row) < 2:  # Skip rows with insufficient data
            return None

        # Parse datetime
        dt = self.validate_datetime(row[0])
        if not dt:
            return None

        processed_row = {
            "timestamp": dt,
            "datetime_str": dt.isoformat(),
            "measurement_type": row[1].strip() if len(row) > 1 else None,
        }

        # Process numeric columns
        for i, header in enumerate(self.data_headers[2:], start=2):
            if i < len(row):
                value = self.sanitize_numeric_value(row[i])
                processed_row[header] = value
            else:
                processed_row[header] = None

        return processed_row

    def load_csv_file(self, file_path: str) -> bool:
        """Load and process the CSV file."""
        try:
            with open(file_path, "r", encoding="utf-8") as file:
                lines = file.readlines()

            if not lines:
                print(f"Error: Empty file {file_path}")
                return False

            # Parse header information
            data_start_line = 0

            for i, line in enumerate(lines):
                line = line.strip()
                if not line:
                    continue

                if self.parse_header_line(line):
                    continue

                # Look for column headers
                if "Date Time" in line and "Type" in line:
                    self.data_headers = self.parse_column_headers(line)
                    data_start_line = i + 1
                    break

            if not self.data_headers:
                print("Error: Could not find data headers in CSV file")
                return False

            # Process data rows
            for line_num, line in enumerate(
                lines[data_start_line:], start=data_start_line + 1
            ):
                line = line.strip()
                if not line:
                    continue

                row = [cell.strip() for cell in line.split(",")]
                processed_row = self.process_data_row(row)

                if processed_row:
                    processed_row["line_number"] = line_num
                    self.processed_data.append(processed_row)
                else:
                    print(f"Warning: Skipped invalid row at line {line_num}")

            print(f"Successfully processed {len(self.processed_data)} data rows")
            return True

        except Exception as e:
            print(f"Error reading file {file_path}: {e}")
            return False

    def export_to_csv(self, output_path: str) -> bool:
        """Export cleaned data to CSV format."""
        if not self.processed_data:
            print("No data to export")
            return False

        try:
            with open(output_path, "w", newline="", encoding="utf-8") as csvfile:
                # Get all unique field names
                fieldnames = set()
                for row in self.processed_data:
                    fieldnames.update(row.keys())

                fieldnames = sorted(fieldnames)
                # Ensure timestamp and datetime_str are first
                priority_fields = ["timestamp", "datetime_str", "measurement_type"]
                ordered_fields = []

                for field in priority_fields:
                    if field in fieldnames:
                        ordered_fields.append(field)
                        fieldnames.remove(field)

                ordered_fields.extend(sorted(fieldnames))

                writer = csv.DictWriter(csvfile, fieldnames=ordered_fields)

                # Write header comment
                csvfile.write(
                    f"# GQ GMC Data - Processed on {datetime.now().isoformat()}\n"
                )
                if self.header_info:
                    csvfile.write(
                        f"# Source: {self.header_info.get('manufacturer', '')} "
                        f"{self.header_info.get('software', '')} "
                        f"{self.header_info.get('version', '')}\n"
                    )

                writer.writeheader()

                for row in self.processed_data:
                    # Convert timestamp to string for CSV output
                    output_row = row.copy()
                    if "timestamp" in output_row and output_row["timestamp"]:
                        output_row["timestamp"] = output_row["timestamp"].isoformat()
                    writer.writerow(output_row)

            print(f"CSV exported to: {output_path}")
            return True

        except Exception as e:
            print(f"Error exporting CSV: {e}")
            return False

    def export_to_tsv(self, output_path: str) -> bool:
        """Export cleaned data to TSV format."""
        if not self.processed_data:
            print("No data to export")
            return False

        try:
            with open(output_path, "w", newline="", encoding="utf-8") as tsvfile:
                # Get all unique field names
                fieldnames = set()
                for row in self.processed_data:
                    fieldnames.update(row.keys())

                fieldnames = sorted(fieldnames)
                # Ensure timestamp and datetime_str are first
                priority_fields = ["timestamp", "datetime_str", "measurement_type"]
                ordered_fields = []

                for field in priority_fields:
                    if field in fieldnames:
                        ordered_fields.append(field)
                        fieldnames.remove(field)

                ordered_fields.extend(sorted(fieldnames))

                writer = csv.DictWriter(
                    tsvfile, fieldnames=ordered_fields, delimiter="\t"
                )

                # Write header comment
                tsvfile.write(
                    f"# GQ GMC Data - Processed on {datetime.now().isoformat()}\n"
                )
                if self.header_info:
                    tsvfile.write(
                        f"# Source: {self.header_info.get('manufacturer', '')} "
                        f"{self.header_info.get('software', '')} "
                        f"{self.header_info.get('version', '')}\n"
                    )

                writer.writeheader()

                for row in self.processed_data:
                    # Convert timestamp to string for TSV output
                    output_row = row.copy()
                    if "timestamp" in output_row and output_row["timestamp"]:
                        output_row["timestamp"] = output_row["timestamp"].isoformat()
                    writer.writerow(output_row)

            print(f"TSV exported to: {output_path}")
            return True

        except Exception as e:
            print(f"Error exporting TSV: {e}")
            return False

    def get_schema_columns(self) -> List[str]:
        """Get the column names that match the existing PostgreSQL schema."""
        # Define the exact column order from the existing schema
        schema_columns = [
            "timestamp",
            "measurement_type",
            "usv_h",
            "cpm",
        ]

        # Add all 60 channel columns as defined in the schema
        for i in range(1, 61):
            schema_columns.append(f"channel_{i}_cps")

        # Add the remaining columns
        schema_columns.append("line_number")

        return schema_columns

    def export_to_postgresql(self, output_path: str) -> bool:
        """Export data as PostgreSQL INSERT commands for existing schema."""
        if not self.processed_data:
            print("No data to export")
            return False

        try:
            with open(output_path, "w", encoding="utf-8") as sqlfile:
                # Write header
                sqlfile.write("-- GQ GMC Data - PostgreSQL Data Insert\n")
                sqlfile.write(f"-- Generated on {datetime.now().isoformat()}\n")
                if self.header_info:
                    sqlfile.write(
                        f"-- Source: {self.header_info.get('manufacturer', '')} "
                        f"{self.header_info.get('software', '')} "
                        f"{self.header_info.get('version', '')}\n"
                    )
                sqlfile.write(
                    "-- This file contains INSERT statements for the existing gmc_radiation_data table\n"
                )
                sqlfile.write(
                    "-- Make sure the database schema is already created before running this file\n"
                )
                sqlfile.write("\n")

                # Get schema columns in the correct order
                schema_columns = self.get_schema_columns()

                # Start transaction
                sqlfile.write("BEGIN;\n\n")
                sqlfile.write("-- Insert radiation measurement data\n")

                # Process data in batches
                batch_size = 100
                for i, row in enumerate(self.processed_data):
                    if i % batch_size == 0:
                        sqlfile.write(
                            f"-- Batch {i // batch_size + 1} (rows {i + 1} to {min(i + batch_size, len(self.processed_data))})\n"
                        )

                    # Prepare values for each column in schema order
                    values = []

                    for col in schema_columns:
                        if col == "timestamp":
                            if row.get("timestamp"):
                                timestamp_val = row["timestamp"].strftime(
                                    "%Y-%m-%d %H:%M:%S"
                                )
                                values.append(f"'{timestamp_val}'")
                            else:
                                values.append("NULL")
                        elif col == "measurement_type":
                            val = row.get("measurement_type")
                            if val is not None:
                                escaped_val = str(val).replace("'", "''")
                                values.append(f"'{escaped_val}'")
                            else:
                                values.append("NULL")
                        elif col == "usv_h":
                            val = row.get("usv_per_h")
                            values.append(str(val) if val is not None else "NULL")
                        elif col == "cpm":
                            val = row.get("cpm")
                            values.append(str(int(val)) if val is not None else "NULL")
                        elif col == "line_number":
                            val = row.get("line_number")
                            values.append(str(int(val)) if val is not None else "NULL")
                        elif col.startswith("channel_") and col.endswith("_cps"):
                            # Handle channel data
                            val = row.get(col)
                            values.append(str(int(val)) if val is not None else "NULL")
                        else:
                            # Handle any other columns that might exist in the data
                            val = row.get(col)
                            if val is not None:
                                if isinstance(val, str):
                                    escaped_val = val.replace("'", "''")
                                    values.append(f"'{escaped_val}'")
                                else:
                                    values.append(str(val))
                            else:
                                values.append("NULL")

                    # Create INSERT statement
                    values_str = ", ".join(values)
                    insert_sql = f"INSERT INTO gmc_radiation_data ({', '.join(schema_columns)}) VALUES ({values_str});\n"
                    sqlfile.write(insert_sql)

                    # Add blank line every batch for readability
                    if (i + 1) % batch_size == 0:
                        sqlfile.write("\n")

                sqlfile.write("\nCOMMIT;\n")
                sqlfile.write(
                    f"\n-- Successfully inserted {len(self.processed_data)} radiation measurement records\n"
                )

            print(f"PostgreSQL data file exported to: {output_path}")
            print(
                f"Contains {len(self.processed_data)} INSERT statements for existing schema"
            )
            return True

        except Exception as e:
            print(f"Error exporting PostgreSQL data file: {e}")
            return False

    def get_summary_stats(self) -> Dict:
        """Get summary statistics of the processed data."""
        if not self.processed_data:
            return {}

        stats = {
            "total_records": len(self.processed_data),
            "date_range": {
                "start": min(
                    row["timestamp"] for row in self.processed_data if row["timestamp"]
                ),
                "end": max(
                    row["timestamp"] for row in self.processed_data if row["timestamp"]
                ),
            },
            "measurement_types": set(
                row["measurement_type"]
                for row in self.processed_data
                if row["measurement_type"]
            ),
        }

        # Calculate radiation statistics if available
        usv_values = [
            row.get("usv_per_h")
            for row in self.processed_data
            if row.get("usv_per_h") is not None
        ]
        if usv_values:
            stats["radiation_stats"] = {
                "min_usv_h": min(usv_values),
                "max_usv_h": max(usv_values),
                "avg_usv_h": sum(usv_values) / len(usv_values),
                "count": len(usv_values),
            }

        cpm_values = [
            row.get("cpm") for row in self.processed_data if row.get("cpm") is not None
        ]
        if cpm_values:
            stats["cpm_stats"] = {
                "min_cpm": min(cpm_values),
                "max_cpm": max(cpm_values),
                "avg_cpm": sum(cpm_values) / len(cpm_values),
                "count": len(cpm_values),
            }

        return stats


def main():
    """Main function to run the data processor."""
    parser = argparse.ArgumentParser(
        description="Process and sanitize GQ GMC-800 radiation detector CSV data"
    )
    parser.add_argument("input_file", help="Input CSV file from GQ GMC Data Viewer")
    parser.add_argument(
        "-o",
        "--output-dir",
        default="./output",
        help="Output directory for processed files (default: ./output)",
    )
    parser.add_argument("--csv", action="store_true", help="Export to CSV format")
    parser.add_argument("--tsv", action="store_true", help="Export to TSV format")
    parser.add_argument(
        "--postgresql", action="store_true", help="Export PostgreSQL upsert commands"
    )
    parser.add_argument("--all", action="store_true", help="Export to all formats")
    parser.add_argument("--stats", action="store_true", help="Show summary statistics")

    args = parser.parse_args()

    # If no specific format is requested, export all
    if not any([args.csv, args.tsv, args.postgresql]):
        args.all = True

    # Validate input file
    if not os.path.exists(args.input_file):
        print(f"Error: Input file '{args.input_file}' not found")
        sys.exit(1)

    # Create output directory
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Initialize processor
    processor = GMCDataProcessor()

    # Process the input file
    print(f"Processing file: {args.input_file}")
    if not processor.load_csv_file(args.input_file):
        print("Failed to process input file")
        sys.exit(1)

    # Generate output filename base
    input_path = Path(args.input_file)
    base_name = input_path.stem + "_cleaned"

    # Export to requested formats
    success = True

    if args.all or args.csv:
        csv_output = output_dir / f"{base_name}.csv"
        success &= processor.export_to_csv(str(csv_output))

    if args.all or args.tsv:
        tsv_output = output_dir / f"{base_name}.tsv"
        success &= processor.export_to_tsv(str(tsv_output))

    if args.all or args.postgresql:
        sql_output = output_dir / f"{base_name}_upsert.sql"
        success &= processor.export_to_postgresql(str(sql_output))

    # Show summary statistics
    if args.stats or args.all:
        stats = processor.get_summary_stats()
        print("\n=== Summary Statistics ===")
        print(f"Total records: {stats.get('total_records', 0)}")

        if "date_range" in stats:
            print(
                f"Date range: {stats['date_range']['start']} to {stats['date_range']['end']}"
            )

        if "measurement_types" in stats:
            print(f"Measurement types: {', '.join(stats['measurement_types'])}")

        if "radiation_stats" in stats:
            rad_stats = stats["radiation_stats"]
            print(
                f"Radiation (µSv/h): {rad_stats['min_usv_h']:.6f} - {rad_stats['max_usv_h']:.6f} "
                f"(avg: {rad_stats['avg_usv_h']:.6f})"
            )

        if "cpm_stats" in stats:
            cpm_stats = stats["cpm_stats"]
            print(
                f"CPM: {cpm_stats['min_cpm']} - {cpm_stats['max_cpm']} "
                f"(avg: {cpm_stats['avg_cpm']:.1f})"
            )

    if success:
        print("\nData processing completed successfully!")
    else:
        print("\nSome errors occurred during processing")
        sys.exit(1)


if __name__ == "__main__":
    main()

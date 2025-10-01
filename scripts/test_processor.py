#!/usr/bin/env python3
"""
Test script for GMC Data Processor

This script demonstrates how to use the clean_data.py module
to process GQ GMC-800 radiation detector data.
"""

import sys
from pathlib import Path

# Add the scripts directory to the path
sys.path.append(str(Path(__file__).parent))

from clean_data import GMCDataProcessor


def test_processor():
    """Test the GMC data processor with the sample file."""

    # Define file paths
    base_dir = Path(__file__).parent.parent
    input_file = base_dir / "20250930_16_31_43.csv"
    output_dir = base_dir / "output"

    print(f"Input file: {input_file}")
    print(f"Output directory: {output_dir}")

    # Check if input file exists
    if not input_file.exists():
        print(f"Error: Input file {input_file} not found")
        return False

    # Create output directory
    output_dir.mkdir(exist_ok=True)

    # Initialize processor
    processor = GMCDataProcessor()

    # Process the data
    print("\nProcessing data...")
    if not processor.load_csv_file(str(input_file)):
        print("Failed to process input file")
        return False

    # Export to all formats
    base_name = input_file.stem + "_cleaned"

    print("\nExporting to CSV...")
    csv_output = output_dir / f"{base_name}.csv"
    processor.export_to_csv(str(csv_output))

    print("Exporting to TSV...")
    tsv_output = output_dir / f"{base_name}.tsv"
    processor.export_to_tsv(str(tsv_output))

    print("Exporting to PostgreSQL...")
    sql_output = output_dir / f"{base_name}_upsert.sql"
    processor.export_to_postgresql(str(sql_output))

    # Show statistics
    print("\n=== Summary Statistics ===")
    stats = processor.get_summary_stats()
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

    print("\nProcessing completed successfully!")
    return True


if __name__ == "__main__":
    test_processor()

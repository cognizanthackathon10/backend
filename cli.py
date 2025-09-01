import argparse
import os
import sys

from secure_code_analyzer.core.scanner import scan_file
from secure_code_analyzer.core.reporters import (
    generate_json_report,
    generate_html_report,
)


def collect_files(paths):
    """
    Collect all .js and .php files from given paths.
    Supports both individual files and directories.
    """
    files = []
    for path in paths:
        if os.path.isfile(path):
            if path.endswith((".js", ".php")):
                files.append(path)
        elif os.path.isdir(path):
            for root, _, filenames in os.walk(path):
                for fname in filenames:
                    if fname.endswith((".js", ".php")):
                        files.append(os.path.join(root, fname))
        else:
            print(f"[WARNING] {path} does not exist, skipping.")
    return files


def main():
    parser = argparse.ArgumentParser(description="Secure Code Analyzer CLI")
    parser.add_argument(
        "targets",
        nargs="+",
        help="Files or directories to scan (e.g., samples/js/ samples/php/)"
    )
    parser.add_argument(
        "--summary",
        action="store_true",
        help="Show a summary of the scan in the terminal"
    )
    parser.add_argument(
        "--out",
        type=str,
        default="reports/report.json",
        help="Path to save JSON report (HTML will be saved alongside)"
    )

    args = parser.parse_args()

    # Collect files from inputs
    files_to_scan = collect_files(args.targets)

    if not files_to_scan:
        print("❌ No .js or .php files found to scan.")
        sys.exit(1)

    all_issues = []

    for file in files_to_scan:
        try:
            issues = scan_file(file)
            if issues:
                print(f"\nFound {len(issues)} issues in {file}:")
                for issue in issues:
                    print(f"  [{issue['severity']}] {issue['file']}:{issue['line']} - {issue['message']}")
                all_issues.extend(issues)
            else:
                print(f"\nNo issues found in {file}")
        except Exception as e:
            print(f"\n[ERROR] Could not scan {file}: {e}")
            all_issues.append({
                "severity": "LOW",
                "file": file,
                "line": 0,
                "message": f"Error reading file: {e}"
            })

    print("\n=== SCAN COMPLETE ===")
    print(f"Total Issues Found: {len(all_issues)} across {len(files_to_scan)} files")

    # Save JSON + HTML reports
    if all_issues:
        generate_json_report(all_issues, args.out)
        html_path = args.out.replace("report.json", "report.html")
        generate_html_report(all_issues, html_path)
        print(f"[+] JSON report saved to {args.out}")
        print(f"[+] HTML report saved to {html_path}")


if __name__ == "__main__":
    main()

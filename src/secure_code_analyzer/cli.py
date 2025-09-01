import argparse
import os
import sys
import tempfile
import json
from flask import Flask, request, jsonify
from werkzeug.utils import secure_filename
from flask_cors import CORS

from secure_code_analyzer.core.scanner import scan_file
from secure_code_analyzer.core.reporters import generate_json_report, generate_html_report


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
        help="Path to save JSON report"
    )
    parser.add_argument(
        "--html",
        type=str,
        default="reports/report.html",
        help="Path to save HTML report"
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
        generate_html_report(all_issues, args.html)
        print(f"[+] JSON report saved to {args.out}")
        print(f"[+] HTML report saved to {args.html}")


def create_app():
    """Create Flask application for file upload and analysis."""
    app = Flask(__name__)
    CORS(app)  # Enable CORS for frontend integration

    # Configure upload settings
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
    app.config['UPLOAD_FOLDER'] = tempfile.gettempdir()

    @app.route('/upload', methods=['POST'])
    def upload_file():
        """Handle file upload and analysis."""
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400

        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400

        # Validate file extension
        if not file.filename.lower().endswith(('.js', '.php')):
            return jsonify({'error': 'Only .js and .php files are supported'}), 400

        try:
            # Save uploaded file temporarily
            filename = secure_filename(file.filename)
            temp_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(temp_path)

            # Scan the uploaded file
            issues = scan_file(temp_path)

            # Clean up temporary file
            try:
                os.remove(temp_path)
            except OSError:
                pass  # Ignore cleanup errors

            # Return scan results
            return jsonify({
                'success': True,
                'issues': issues,
                'total_issues': len(issues),
                'file_name': filename
            })

        except Exception as e:
            # Clean up on error
            try:
                if 'temp_path' in locals():
                    os.remove(temp_path)
            except OSError:
                pass

            return jsonify({'error': f'Analysis failed: {str(e)}'}), 500

    @app.route('/health', methods=['GET'])
    def health_check():
        """Health check endpoint."""
        return jsonify({'status': 'healthy', 'service': 'secure-code-analyzer'})

    @app.route('/reports/report.json', methods=['GET'])
    def get_report():
        """Serve the latest report.json file."""
        try:
            report_path = os.path.join(os.getcwd(), 'reports', 'report.json')
            if os.path.exists(report_path):
                with open(report_path, 'r') as f:
                    report_data = json.load(f)
                return jsonify(report_data)
            else:
                return jsonify({'error': 'Report not found'}), 404
        except Exception as e:
            return jsonify({'error': f'Failed to load report: {str(e)}'}), 500

    return app


def run_web_server(port=5000, host='0.0.0.0'):
    """Run the Flask web server."""
    app = create_app()
    print(f"🚀 Starting Secure Code Analyzer Web Server on http://{host}:{port}")
    print("📁 Upload endpoint: POST /upload (accepts .js and .php files)")
    print("💚 Health check: GET /health")
    print("Press Ctrl+C to stop the server")
    app.run(host=host, port=port, debug=False)


def main_scan(args):
    """Main scanning function (extracted for reuse)."""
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
        generate_html_report(all_issues, args.html)
        print(f"[+] JSON report saved to {args.out}")
        print(f"[+] HTML report saved to {args.html}")


if __name__ == "__main__":
    # Check if first argument is 'serve' to determine mode
    if len(sys.argv) > 1 and sys.argv[1] == 'serve':
        # Web server mode
        parser = argparse.ArgumentParser(description="Secure Code Analyzer Web Server")
        parser.add_argument(
            "--port",
            type=int,
            default=5000,
            help="Port to run the web server on (default: 5000)"
        )
        parser.add_argument(
            "--host",
            type=str,
            default="0.0.0.0",
            help="Host to bind the web server to (default: 0.0.0.0)"
        )
        args = parser.parse_args(sys.argv[2:])  # Skip 'serve'
        run_web_server(port=args.port, host=args.host)
    else:
        # CLI scan mode (backward compatible)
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
            help="Path to save JSON report"
        )
        parser.add_argument(
            "--html",
            type=str,
            default="reports/report.html",
            help="Path to save HTML report"
        )

        args = parser.parse_args()
        main_scan(args)




#!/usr/bin/env python3
"""
Health check script for career-pilot connectors and dependencies.
Run before routines to verify all systems are operational.
"""

import sys
import subprocess
from pathlib import Path
from typing import Dict, Tuple


def check_python_version() -> Tuple[bool, str]:
    """Check Python version is 3.8+"""
    version = sys.version_info
    if version.major == 3 and version.minor >= 8:
        return True, f"Python {version.major}.{version.minor}.{version.micro}"
    return False, f"Python {version.major}.{version.minor} (need 3.8+)"


def check_required_packages() -> Tuple[bool, str]:
    """Check required Python packages are installed"""
    required = ['yaml', 'requests']
    missing = []

    for package in required:
        try:
            __import__(package)
        except ImportError:
            missing.append(package)

    if missing:
        return False, f"Missing packages: {', '.join(missing)}"
    return True, "All required packages installed"


def check_local_directory() -> Tuple[bool, str]:
    """Check local directory exists and is writable"""
    local_dir = Path("local")
    if not local_dir.exists():
        return False, "local/ directory does not exist"

    test_file = local_dir / ".health_check_test"
    try:
        test_file.write_text("test")
        test_file.unlink()
        return True, "local/ directory is writable"
    except Exception as e:
        return False, f"local/ directory not writable: {str(e)}"


def check_tracker_file() -> Tuple[bool, str]:
    """Check tracker.md exists"""
    tracker = Path("local/tracker.md")
    if not tracker.exists():
        return False, "local/tracker.md not found"
    return True, f"Tracker found ({tracker.stat().st_size} bytes)"


def check_candidate_profile() -> Tuple[bool, str]:
    """Check candidate_profile.yaml exists and is valid"""
    profile = Path("local/candidate_profile.yaml")
    if not profile.exists():
        return False, "local/candidate_profile.yaml not found"

    try:
        import yaml
        with open(profile) as f:
            data = yaml.safe_load(f)
            if not data or 'candidate' not in data:
                return False, "Invalid candidate_profile.yaml format"
        return True, "Candidate profile valid"
    except Exception as e:
        return False, f"Error reading profile: {str(e)}"


def check_git_repository() -> Tuple[bool, str]:
    """Check if running in git repository (optional)"""
    try:
        result = subprocess.run(
            ["git", "status"],
            capture_output=True,
            timeout=5
        )
        if result.returncode == 0:
            return True, "Git repository detected"
        return False, "Not a git repository"
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False, "Git not available"


def run_health_checks(verbose: bool = False) -> Dict[str, Tuple[bool, str]]:
    """Run all health checks"""
    checks = {
        "Python Version": check_python_version(),
        "Required Packages": check_required_packages(),
        "Local Directory": check_local_directory(),
        "Tracker File": check_tracker_file(),
        "Candidate Profile": check_candidate_profile(),
        "Git Repository": check_git_repository(),
    }

    return checks


def main():
    """Main entry point"""
    import argparse
    parser = argparse.ArgumentParser(description="Health check for career-pilot")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    args = parser.parse_args()

    print("🏥 Running career-pilot health checks...\n")

    checks = run_health_checks(args.verbose)
    all_passed = True

    for name, (passed, message) in checks.items():
        status = "✅" if passed else "❌"
        print(f"{status} {name}: {message}")
        if not passed:
            all_passed = False

    print()

    if all_passed:
        print("✅ All health checks passed!")
        return 0
    else:
        print("❌ Some health checks failed. Please fix issues before running routines.")
        return 1


if __name__ == "__main__":
    sys.exit(main())

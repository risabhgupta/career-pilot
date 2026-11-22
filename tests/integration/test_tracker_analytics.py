"""Integration tests for tracker and analytics workflow"""
import pytest
from pathlib import Path
from datetime import datetime
import sys

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "scripts"))

from analytics_engine import AnalyticsEngine


@pytest.mark.integration
def test_tracker_to_analytics_workflow(sample_tracker_md):
    """Test complete workflow from tracker to analytics"""
    # Initialize engine
    engine = AnalyticsEngine(sample_tracker_md.parent, tracker_path=sample_tracker_md)

    # Step 1: Parse tracker
    applications = engine.parse_tracker()
    assert len(applications) > 0, "Should parse applications from tracker"

    # Step 2: Compute metrics
    metrics = engine.compute_metrics(applications)
    assert metrics.total_applications == len(applications)

    # Step 3: Verify metrics are computed correctly
    assert metrics.responses >= 0
    assert metrics.interviews >= 0
    assert metrics.offers >= 0

    # Step 4: Response rate calculation
    if metrics.total_applications > 0:
        expected_response_rate = (metrics.responses / metrics.total_applications) * 100
        assert abs(metrics.response_rate - expected_response_rate) < 0.01

    # Step 5: Verify breakdowns exist
    assert metrics.by_source is not None
    assert metrics.by_resume_version is not None


@pytest.mark.integration
def test_analytics_with_real_tracker_format(temp_dir):
    """Test analytics with realistic tracker format"""
    # Create a more realistic tracker
    tracker_path = temp_dir / "tracker.md"
    tracker_content = """# Job Application Tracker

Generated: 2025-01-20

## Applications

### Google - Senior Software Engineer
- **Applied:** 2025-01-10
- **Source:** LinkedIn
- **CV Version:** technical-v2
- **Status:** Interview Scheduled
- **Response Date:** 2025-01-12
- **Interview Date:** 2025-01-25
- **Job Type:** Backend
- **Company Size:** Large (10,000+)

### Startup Inc - Full Stack Engineer
- **Applied:** 2025-01-11
- **Source:** Company Website
- **CV Version:** startup-focused-v1
- **Status:** Rejected
- **Response Date:** 2025-01-14
- **Job Type:** Fullstack

### Tech Corp - Backend Engineer
- **Applied:** 2025-01-12
- **Source:** Indeed
- **CV Version:** technical-v2
- **Status:** Applied
- **Job Type:** Backend

## Statistics

Total Applications: 3
Responses: 2
Response Rate: 66.7%
"""

    tracker_path.write_text(tracker_content)

    # Run analytics
    engine = AnalyticsEngine(temp_dir, tracker_path=tracker_path)
    applications = engine.parse_tracker()

    assert len(applications) == 3

    # Verify data is parsed correctly
    assert applications[0].company == "Google"
    assert applications[0].status == "Interview Scheduled"
    assert applications[1].company == "Startup Inc"
    assert applications[1].status == "Rejected"

    # Compute metrics
    metrics = engine.compute_metrics(applications)
    assert metrics.total_applications == 3
    assert metrics.responses == 2  # Google and Startup Inc responded


@pytest.mark.integration
def test_metrics_generation_with_varied_data(temp_dir):
    """Test metrics generation with varied application data"""
    tracker_path = temp_dir / "tracker.md"

    # Create tracker with applications from multiple sources and resume versions
    apps_md = []
    sources = ["LinkedIn", "Indeed", "Company Website", "Referral"]
    versions = ["technical-v2", "fullstack-v1", "leadership-v1"]
    statuses = ["Applied", "Response Received", "Interview Scheduled", "Rejected", "Offer Received"]

    for i in range(50):
        app_md = f"""### Company{i} - Engineer{i}
- **Applied:** 2025-01-{(i % 28) + 1:02d}
- **Source:** {sources[i % len(sources)]}
- **CV Version:** {versions[i % len(versions)]}
- **Status:** {statuses[i % len(statuses)]}
- **Job Type:** Backend
"""
        apps_md.append(app_md)

    tracker_content = "# Job Application Tracker\n\n## Applications\n\n" + "\n\n".join(apps_md)
    tracker_path.write_text(tracker_content)

    # Run analytics
    engine = AnalyticsEngine(temp_dir, tracker_path=tracker_path)
    applications = engine.parse_tracker()
    metrics = engine.compute_metrics(applications)

    # Verify comprehensive metrics
    assert metrics.total_applications == 50

    # Verify source breakdown
    assert len(metrics.by_source) > 0
    for source in sources:
        if source in metrics.by_source:
            assert metrics.by_source[source].total_applications > 0

    # Verify resume version breakdown
    assert len(metrics.by_resume_version) > 0
    for version in versions:
        if version in metrics.by_resume_version:
            assert metrics.by_resume_version[version].total_applications > 0


@pytest.mark.integration
@pytest.mark.slow
def test_end_to_end_analytics_report_generation(temp_dir, sample_tracker_md):
    """Test generating a complete analytics report"""
    engine = AnalyticsEngine(sample_tracker_md.parent, tracker_path=sample_tracker_md)

    # Parse
    applications = engine.parse_tracker()

    # Compute
    metrics = engine.compute_metrics(applications)

    # Generate report (simplified version)
    report_lines = []
    report_lines.append("# Job Search Analytics Report")
    report_lines.append(f"\nTotal Applications: {metrics.total_applications}")
    report_lines.append(f"Responses: {metrics.responses}")
    report_lines.append(f"Response Rate: {metrics.response_rate:.1f}%")

    if metrics.by_source:
        report_lines.append("\n## By Source:")
        for source, source_metrics in metrics.by_source.items():
            report_lines.append(f"- {source}: {source_metrics.total_applications} apps, {source_metrics.response_rate:.1f}% response rate")

    report = "\n".join(report_lines)

    # Verify report contains expected sections
    assert "Total Applications" in report
    assert "Response Rate" in report
    if metrics.by_source:
        assert "By Source" in report

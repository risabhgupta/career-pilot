"""Unit tests for analytics_engine.py"""
import pytest
from datetime import datetime, timedelta
from pathlib import Path
import sys

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "scripts"))

from analytics_engine import (
    Application,
    Metrics,
    AnalyticsEngine,
    status_stage
)


@pytest.mark.unit
class TestStatusStage:
    """Test status stage classification"""

    def test_no_response_statuses(self):
        """Test statuses that indicate no response yet"""
        assert status_stage("Applied") == 0
        assert status_stage("Submitted") == 0
        assert status_stage("Under Review") == 0
        assert status_stage("Received") == 0
        assert status_stage("") == 0
        assert status_stage(None) == 0

    def test_rejection_statuses(self):
        """Test rejection status classification"""
        assert status_stage("Rejected") == 1
        assert status_stage("Not selected") == 1
        assert status_stage("Declined") == 1
        assert status_stage("No longer under consideration") == 1

    def test_screen_statuses(self):
        """Test screening stage classification"""
        assert status_stage("Screen scheduled") == 2
        assert status_stage("Assessment sent") == 2
        assert status_stage("Recruiter call") == 2
        assert status_stage("Take-home assignment") == 2
        assert status_stage("OA sent") == 2

    def test_interview_statuses(self):
        """Test interview stage classification"""
        assert status_stage("Interview scheduled") == 3
        assert status_stage("Onsite interview") == 3
        assert status_stage("Final round") == 3
        assert status_stage("Hiring manager call") == 3

    def test_offer_statuses(self):
        """Test offer stage classification"""
        assert status_stage("Offer received") == 4
        assert status_stage("Offer accepted") == 4


@pytest.mark.unit
class TestApplication:
    """Test Application dataclass"""

    def test_application_creation(self):
        """Test creating an application record"""
        app = Application(
            company="Acme Corp",
            role="Senior Engineer",
            source="LinkedIn",
            applied_date=datetime(2025, 1, 10),
            status="Applied",
            resume_version="technical-v2"
        )
        assert app.company == "Acme Corp"
        assert app.stage == 0
        assert not app.has_response

    def test_time_to_response(self):
        """Test time to response calculation"""
        app = Application(
            company="Acme Corp",
            role="Engineer",
            source="LinkedIn",
            applied_date=datetime(2025, 1, 10),
            status="Response Received",
            resume_version="technical-v2",
            response_date=datetime(2025, 1, 15)
        )
        assert app.time_to_response_days == 5.0

    def test_has_response_property(self):
        """Test has_response property for different statuses"""
        # No response
        app1 = Application(
            company="A", role="R", source="S",
            applied_date=datetime(2025, 1, 10),
            status="Applied", resume_version="v1"
        )
        assert not app1.has_response

        # Has response (rejection)
        app2 = Application(
            company="A", role="R", source="S",
            applied_date=datetime(2025, 1, 10),
            status="Rejected", resume_version="v1",
            response_date=datetime(2025, 1, 15)
        )
        assert app2.has_response

        # Has response (interview)
        app3 = Application(
            company="A", role="R", source="S",
            applied_date=datetime(2025, 1, 10),
            status="Interview scheduled", resume_version="v1",
            response_date=datetime(2025, 1, 15)
        )
        assert app3.has_response


@pytest.mark.unit
class TestMetrics:
    """Test Metrics dataclass"""

    def test_metrics_creation(self):
        """Test creating metrics with default values"""
        metrics = Metrics()
        assert metrics.total_applications == 0
        assert metrics.response_rate == 0.0
        assert metrics.by_source == {}

    def test_metrics_with_data(self):
        """Test metrics with actual data"""
        metrics = Metrics(
            total_applications=100,
            responses=10,
            interviews=5,
            offers=1
        )
        assert metrics.total_applications == 100
        assert metrics.responses == 10


@pytest.mark.unit
class TestAnalyticsEngine:
    """Test AnalyticsEngine class"""

    def test_engine_initialization(self, temp_dir):
        """Test initializing analytics engine"""
        engine = AnalyticsEngine(temp_dir)
        assert engine.local_dir == temp_dir
        assert engine.tracker_path == temp_dir / "tracker.md"
        assert engine.analytics_path == temp_dir / "analytics.yaml"
        assert engine.min_age_days == 14
        assert engine.min_sample_size == 20

    def test_parse_tracker_empty(self, temp_dir):
        """Test parsing non-existent tracker"""
        engine = AnalyticsEngine(temp_dir)
        applications = engine.parse_tracker()
        assert applications == []

    def test_parse_tracker_with_data(self, sample_tracker_md):
        """Test parsing tracker with application data"""
        engine = AnalyticsEngine(sample_tracker_md.parent, tracker_path=sample_tracker_md)
        applications = engine.parse_tracker()

        assert len(applications) == 4
        assert applications[0].company == "Acme Corp"
        assert applications[0].status == "Applied"
        assert applications[1].company == "Tech Startup"
        assert applications[1].status == "Response Received"
        assert applications[2].status == "Interview Scheduled"
        assert applications[3].status == "Offer Received"

    def test_compute_metrics_empty(self):
        """Test computing metrics with no data"""
        engine = AnalyticsEngine(Path("/tmp"))
        metrics = engine.compute_metrics([])

        assert metrics.total_applications == 0
        assert metrics.responses == 0
        assert metrics.response_rate == 0.0

    def test_compute_metrics_with_applications(self):
        """Test computing metrics with application data"""
        engine = AnalyticsEngine(Path("/tmp"))

        # Create test applications
        apps = [
            Application(
                company=f"Company{i}",
                role="Engineer",
                source="LinkedIn",
                applied_date=datetime(2025, 1, 1) + timedelta(days=i*2),
                status=["Applied", "Rejected", "Interview scheduled"][i % 3],
                resume_version="technical-v2",
                response_date=datetime(2025, 1, 5) + timedelta(days=i*2) if i % 3 != 0 else None
            )
            for i in range(30)
        ]

        metrics = engine.compute_metrics(apps)

        assert metrics.total_applications == 30
        assert metrics.responses > 0
        assert metrics.response_rate > 0

    def test_compute_metrics_by_source(self):
        """Test breakdown by source"""
        engine = AnalyticsEngine(Path("/tmp"))

        apps = [
            Application(
                company=f"Co{i}", role="Eng",
                source=["LinkedIn", "Indeed"][i % 2],
                applied_date=datetime(2025, 1, 1),
                status="Applied", resume_version="v1"
            )
            for i in range(20)
        ]

        metrics = engine.compute_metrics(apps)

        assert "LinkedIn" in metrics.by_source
        assert "Indeed" in metrics.by_source
        assert metrics.by_source["LinkedIn"].total_applications == 10
        assert metrics.by_source["Indeed"].total_applications == 10

    def test_compute_metrics_by_resume_version(self):
        """Test breakdown by resume version"""
        engine = AnalyticsEngine(Path("/tmp"))

        apps = [
            Application(
                company=f"Co{i}", role="Eng", source="LinkedIn",
                applied_date=datetime(2025, 1, 1),
                status="Applied",
                resume_version=["technical-v2", "fullstack-v1"][i % 2]
            )
            for i in range(20)
        ]

        metrics = engine.compute_metrics(apps)

        assert "technical-v2" in metrics.by_resume_version
        assert "fullstack-v1" in metrics.by_resume_version

    def test_mature_applications_filtering(self):
        """Test that only mature applications are counted"""
        engine = AnalyticsEngine(Path("/tmp"))
        engine.min_age_days = 14

        today = datetime.now()
        apps = [
            # Recent application (< 14 days)
            Application(
                company="Recent", role="Eng", source="LinkedIn",
                applied_date=today - timedelta(days=5),
                status="Applied", resume_version="v1"
            ),
            # Mature application (> 14 days)
            Application(
                company="Mature", role="Eng", source="LinkedIn",
                applied_date=today - timedelta(days=20),
                status="Applied", resume_version="v1"
            )
        ]

        metrics = engine.compute_metrics(apps)

        # Only mature applications should be counted
        assert metrics.mature_applications == 1


@pytest.mark.unit
def test_analytics_full_workflow(temp_dir, sample_tracker_md):
    """Integration test of full analytics workflow"""
    # Create engine
    engine = AnalyticsEngine(sample_tracker_md.parent, tracker_path=sample_tracker_md)

    # Parse tracker
    applications = engine.parse_tracker()
    assert len(applications) > 0

    # Compute metrics
    metrics = engine.compute_metrics(applications)
    assert metrics.total_applications > 0

    # Check response rate calculation
    if metrics.responses > 0:
        expected_rate = (metrics.responses / metrics.total_applications) * 100
        assert abs(metrics.response_rate - expected_rate) < 0.01

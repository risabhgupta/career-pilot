#!/usr/bin/env python3
"""
Analytics engine for job search performance tracking.
Computes metrics, identifies trends, generates recommendations.
"""

import yaml
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional
from collections import defaultdict
from dataclasses import dataclass, field


@dataclass
class Application:
    """Single application record"""
    company: str
    role: str
    source: str
    applied_date: datetime
    status: str
    resume_version: str
    response_date: Optional[datetime] = None
    role_type: str = "general"
    company_size: str = "unknown"

    @property
    def time_to_response_days(self) -> Optional[float]:
        if self.response_date and self.applied_date and self.has_response:
            return (self.response_date - self.applied_date).total_seconds() / 86400
        return None

    @property
    def stage(self) -> int:
        """0 = no reply yet, 1 = rejected, 2 = screen/assessment, 3 = interview, 4 = offer."""
        return status_stage(self.status)

    @property
    def has_response(self) -> bool:
        # FIX: the old test (status not in applied/ghosted/no_response) counted ATS
        # acknowledgements such as "submitted", "received" or "under review" as replies.
        return self.stage >= 1


# Normalised status vocabulary. Anything not listed counts as "no reply yet".
_STAGE_PATTERNS = [
    (4, r"\b(offer|accepted)\b"),
    (3, r"interview|onsite|on-site|final round|hiring manager"),
    (2, r"screen|assessment|codesignal|hackerrank|take-home|oa\b|recruiter"),
    (1, r"reject|declined|not selected|no longer under consideration|closed by employer"),
]


def status_stage(status: str) -> int:
    s = (status or "").lower()
    for stage, rx in _STAGE_PATTERNS:
        if re.search(rx, s):
            return stage
    return 0


@dataclass
class Metrics:
    """Computed metrics for a time period"""
    total_applications: int = 0
    responses: int = 0
    screens: int = 0
    interviews: int = 0
    offers: int = 0
    rejections: int = 0

    response_rate: float = 0.0
    interview_rate: float = 0.0
    offer_rate: float = 0.0

    avg_time_to_response: Optional[float] = None
    mature_applications: int = 0   # applications old enough to judge (see min_age_days)

    by_source: Dict[str, 'Metrics'] = field(default_factory=dict)
    by_resume_version: Dict[str, 'Metrics'] = field(default_factory=dict)
    by_role_type: Dict[str, 'Metrics'] = field(default_factory=dict)
    by_day_of_week: Dict[str, 'Metrics'] = field(default_factory=dict)


class AnalyticsEngine:
    """Main analytics computation engine"""

    def __init__(self, local_dir: Path, tracker_path: Optional[Path] = None):
        self.local_dir = Path(local_dir)
        self.tracker_path = Path(tracker_path) if tracker_path else self.local_dir / "tracker.md"
        self.analytics_path = self.local_dir / "analytics.yaml"
        self.skipped_rows = 0
        self.min_age_days = 14      # applications younger than this are "too early to judge"
        self.min_sample_size = 20   # per-group sample needed before STOP/RETIRE/INCREASE advice

    def parse_tracker(self) -> List[Application]:
        """Parse tracker.md into structured application records"""
        if not self.tracker_path.exists():
            return []

        applications = []
        with open(self.tracker_path) as f:
            content = f.read()

        # Parse markdown table format
        # Expected format:
        # | Company | Role | Applied | Status | Source | Resume | Updated |
        # |---------|------|---------|--------|--------|--------|---------|
        # | Acme    | SWE  | 2025-01-15 | screened | linkedin | tech-v2 | 2025-01-18 |

        lines = content.split('\n')
        in_table = False
        headers = []

        for line in lines:
            stripped = line.strip()
            if not stripped.startswith('|'):
                in_table = False          # FIX: a new table may have its own header row
                continue
            # FIX: also skip "| --- |" and "|:---|" separator rows, not only "|--"
            if re.match(r'^\|\s*:?-{2,}', stripped):
                continue
            if True:
                parts = [p.strip() for p in line.split('|')[1:-1]]

                if not in_table or (parts and parts[0].lower() == 'company'):
                    headers = [h.lower() for h in parts]
                    in_table = True
                    continue

                if len(parts) >= 5:
                    try:
                        record = dict(zip(headers, parts))

                        applied_date = datetime.strptime(record.get('applied', ''), '%Y-%m-%d')
                        response_date = None

                        if record.get('updated') and record['updated'] != record.get('applied'):
                            try:
                                response_date = datetime.strptime(record['updated'], '%Y-%m-%d')
                            except ValueError:
                                pass

                        app = Application(
                            company=record.get('company', 'Unknown'),
                            role=record.get('role', 'Unknown'),
                            source=record.get('source', 'unknown'),
                            applied_date=applied_date,
                            status=record.get('status', 'applied').lower(),
                            resume_version=record.get('resume', 'default'),
                            response_date=response_date,
                            role_type=self._infer_role_type(record.get('role', '')),
                        )
                        applications.append(app)
                    except (ValueError, KeyError):
                        # Skip malformed rows (e.g. no ISO date in the Applied column)
                        self.skipped_rows += 1
                        continue

        return applications

    def _infer_role_type(self, role_title: str) -> str:
        """Classify role into type for analysis (whole-word matches).

        FIX: the old substring test classified 'Maintenance Engineer' as ml_ai ('ai') and
        anything containing 'ui'/'ml'/'sr' by accident.
        """
        t = role_title.lower()

        def has(*kws):
            return any(re.search(r'\b' + re.escape(k) + r'\b', t) for k in kws)

        if has('staff', 'principal', 'lead', 'head', 'director', 'architect'):
            return 'leadership'
        if has('senior', 'sr', 'sr.'):
            return 'senior'
        if has('backend', 'back-end', 'infrastructure', 'platform', 'systems'):
            return 'backend'
        if has('frontend', 'front-end', 'ui', 'react', 'web'):
            return 'frontend'
        if has('full stack', 'fullstack', 'full-stack'):
            return 'fullstack'
        if has('ml', 'ai', 'machine learning', 'data scientist', 'genai', 'llm'):
            return 'ml_ai'

        return 'general'

    def compute_metrics(self, applications: List[Application],
                       window_days: int = 30, end: Optional[datetime] = None) -> Metrics:
        """Compute all metrics for applications in (end - window_days, end].

        FIX: `end` lets generate_report() compute the previous period. Before, the previous
        period was re-filtered against "now - window", so it was always empty and the trend
        always showed 0.0%.
        FIX: rates use only "mature" applications (older than min_age_days) so a source or
        resume is not judged on applications that went out yesterday.
        FIX: the funnel is cumulative (an offer also counts as interviewed, screened and
        responded); before, each stage only counted rows whose *current* status was that stage.
        """
        end = end or datetime.now()
        cutoff = end - timedelta(days=window_days)
        recent_apps = [a for a in applications if cutoff <= a.applied_date <= end]

        if not recent_apps:
            return Metrics()

        m = Metrics()
        m.total_applications = len(recent_apps)
        mature_cutoff = end - timedelta(days=self.min_age_days)
        mature = [a for a in recent_apps if a.applied_date <= mature_cutoff]
        m.mature_applications = len(mature)

        for app in recent_apps:
            if app.has_response:
                m.responses += 1
            if app.stage >= 2:
                m.screens += 1
            if app.stage >= 3:
                m.interviews += 1
            if app.stage >= 4:
                m.offers += 1
            if app.stage == 1:
                m.rejections += 1

        denom = len(mature)
        if denom > 0:
            m.response_rate = sum(a.has_response for a in mature) / denom * 100
            m.interview_rate = sum(a.stage >= 3 for a in mature) / denom * 100

        if m.interviews > 0:
            m.offer_rate = (m.offers / m.interviews) * 100

        response_times = [a.time_to_response_days for a in recent_apps
                          if a.time_to_response_days is not None]
        if response_times:
            m.avg_time_to_response = sum(response_times) / len(response_times)

        m.by_source = self._breakdown_by_field(recent_apps, 'source', end)
        m.by_resume_version = self._breakdown_by_field(recent_apps, 'resume_version', end)
        m.by_role_type = self._breakdown_by_field(recent_apps, 'role_type', end)
        m.by_day_of_week = self._breakdown_by_day_of_week(recent_apps, end)

        return m

    def _breakdown_by_field(self, apps: List[Application], field: str,
                            end: Optional[datetime] = None) -> Dict[str, Metrics]:
        """Group applications by field and compute metrics for each"""
        grouped = defaultdict(list)
        for app in apps:
            grouped[getattr(app, field)].append(app)
        return self._breakdown_by_field_from_groups(grouped, end)

    def _breakdown_by_day_of_week(self, apps: List[Application],
                                  end: Optional[datetime] = None) -> Dict[str, Metrics]:
        """Analyze by day of week applied"""
        grouped = defaultdict(list)
        days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        for app in apps:
            grouped[days[app.applied_date.weekday()]].append(app)
        return self._breakdown_by_field_from_groups(grouped, end)

    def _breakdown_by_field_from_groups(self, grouped: Dict[str, List[Application]],
                                        end: Optional[datetime] = None) -> Dict[str, Metrics]:
        """Compute metrics for pre-grouped applications (rates over mature applications only)."""
        end = end or datetime.now()
        mature_cutoff = end - timedelta(days=self.min_age_days)
        result = {}
        for key, group_apps in grouped.items():
            m = Metrics()
            m.total_applications = len(group_apps)
            mature = [a for a in group_apps if a.applied_date <= mature_cutoff]
            m.mature_applications = len(mature)
            m.responses = sum(1 for a in group_apps if a.has_response)
            m.interviews = sum(1 for a in group_apps if a.stage >= 3)
            m.offers = sum(1 for a in group_apps if a.stage >= 4)
            if mature:
                m.response_rate = sum(a.has_response for a in mature) / len(mature) * 100
                m.interview_rate = sum(a.stage >= 3 for a in mature) / len(mature) * 100
            if m.interviews > 0:
                m.offer_rate = (m.offers / m.interviews) * 100
            result[key] = m
        return result

    def generate_recommendations(self, metrics: Metrics,
                                applications: List[Application]) -> List[Dict[str, str]]:
        """Generate actionable recommendations based on metrics"""
        recs = []
        n = self.min_sample_size

        # FIX: no verdicts until enough applications are old enough to have had a reply.
        if metrics.mature_applications < n:
            recs.append({
                'priority': 'INFO',
                'category': 'Sample size',
                'action': (f'Too early to judge: only {metrics.mature_applications} applications are '
                           f'older than {self.min_age_days} days (need {n})'),
                'details': 'Keep tracking; most employers reply within 1-3 weeks. No STOP/RETIRE advice yet.'
            })
            return recs

        # Response rate recommendations
        if metrics.response_rate < 5.0:
            recs.append({
                'priority': 'URGENT',
                'category': 'Response Rate',
                'action': 'Response rate below 5% - resume needs immediate optimization',
                'details': 'Focus on ATS keywords, formatting, and targeting more aligned roles'
            })
        elif metrics.response_rate >= 10.0:
            recs.append({
                'priority': 'SUCCESS',
                'category': 'Response Rate',
                'action': f'Excellent response rate ({metrics.response_rate:.1f}%) - maintain current approach',
                'details': 'Your materials and targeting are working well'
            })

        # Source optimization
        for source, m in metrics.by_source.items():
            if m.mature_applications >= max(n, 20) and m.response_rate < 2.0:
                recs.append({
                    'priority': 'URGENT',
                    'category': 'Source',
                    'action': f'STOP applying via {source} ({m.response_rate:.1f}% response rate)',
                    'details': f'{m.total_applications} applications with minimal response'
                })
            elif m.mature_applications >= max(n // 2, 10) and m.response_rate >= 15.0:
                recs.append({
                    'priority': 'HIGH',
                    'category': 'Source',
                    'action': f'INCREASE applications via {source} ({m.response_rate:.1f}% response)',
                    'details': 'This source is performing well - prioritize it'
                })

        # Resume version optimization
        for version, m in metrics.by_resume_version.items():
            if m.mature_applications >= max(n, 30) and m.response_rate < 4.0:
                recs.append({
                    'priority': 'HIGH',
                    'category': 'Resume',
                    'action': f'RETIRE resume version {version} ({m.response_rate:.1f}% response)',
                    'details': 'This version is underperforming - create improved version'
                })
            elif m.mature_applications >= max(n, 20) and m.response_rate >= 10.0:
                recs.append({
                    'priority': 'SUCCESS',
                    'category': 'Resume',
                    'action': f'USE {version} as primary resume ({m.response_rate:.1f}% response)',
                    'details': 'This version performs well - use for similar roles'
                })

        # Interview conversion
        if metrics.interviews >= 3 and metrics.offer_rate < 20.0:
            recs.append({
                'priority': 'HIGH',
                'category': 'Interviews',
                'action': f'Interview-to-offer rate is low ({metrics.offer_rate:.1f}%)',
                'details': 'Focus on interview preparation, practice behavioral and technical questions'
            })

        # Pipeline health
        active_interviews = sum(1 for a in applications if a.stage == 3)

        if active_interviews < 3 and metrics.total_applications > 50:
            recs.append({
                'priority': 'MEDIUM',
                'category': 'Pipeline',
                'action': 'Need more interviews in pipeline (need 3x interviews for 1 offer)',
                'details': f'Currently {active_interviews} active - increase application volume'
            })

        return recs

    def generate_report(self, metrics: Metrics, applications: List[Application],
                       recommendations: List[Dict[str, str]],
                       window_days: int = 30) -> str:
        """Generate markdown analytics report"""

        end_date = datetime.now()
        start_date = end_date - timedelta(days=window_days)

        # Compute previous period for trend
        prev_cutoff = start_date - timedelta(days=window_days)
        prev_apps = [a for a in applications if prev_cutoff <= a.applied_date < start_date]
        prev_metrics = (self.compute_metrics(prev_apps, window_days=window_days, end=start_date)
                        if prev_apps else Metrics())

        trend_response = (metrics.response_rate - prev_metrics.response_rate
                          if prev_metrics.mature_applications > 0 and metrics.mature_applications > 0 else 0.0)
        trend_arrow = "⬆" if trend_response > 1.0 else "⬇" if trend_response < -1.0 else "➡"

        report = f"""# Job Search Analytics Report
Generated: {end_date.strftime('%Y-%m-%d')}
Period: {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}

## Summary
- **Total Applications:** {metrics.total_applications}
- **Response Rate:** {metrics.response_rate:.1f}% {trend_arrow} ({trend_response:+.1f}% from last period)
- **Interview Rate:** {metrics.interview_rate:.1f}%
- **Offers:** {metrics.offers}
- **Active Interviews:** {sum(1 for a in applications if a.stage == 3)}
- **Old enough to judge (applied >{self.min_age_days} days ago):** {metrics.mature_applications}

## North Star Metric: Response Rate
**Current:** {metrics.response_rate:.1f}% (Target: 5-10%)
"""

        if metrics.mature_applications < self.min_sample_size:
            report += (f"⏳ **TOO EARLY** - only {metrics.mature_applications} applications are older than "
                       f"{self.min_age_days} days; rates are not meaningful yet\n")
        elif metrics.response_rate >= 10.0:
            report += "✅ **EXCELLENT** - Well above target\n"
        elif metrics.response_rate >= 5.0:
            report += "✅ **STRONG** - Within target range\n"
        else:
            report += "❌ **NEEDS IMPROVEMENT** - Below target\n"

        report += f"\n**Trend:** {trend_arrow} {abs(trend_response):.1f}% from last period\n"

        # Performance by source
        report += "\n## Performance by Source\n\n"
        report += "| Source | Apps | Judged | Responses | Rate | Status |\n"
        report += "|--------|------|--------|-----------|------|--------|\n"

        sorted_sources = sorted(metrics.by_source.items(),
                               key=lambda x: x[1].response_rate, reverse=True)

        for source, m in sorted_sources:
            status = ""
            if m.mature_applications >= max(self.min_sample_size, 20):
                if m.response_rate >= 15.0:
                    status = "⬆ INCREASE"
                elif m.response_rate < 2.0:
                    status = "❌ STOP"
            elif m.mature_applications == 0:
                status = "too early"

            report += (f"| {source} | {m.total_applications} | {m.mature_applications} | {m.responses} | "
                       f"{m.response_rate:.1f}% | {status} |\n")

        # Resume version performance
        if metrics.by_resume_version:
            report += "\n## Resume Version Performance\n\n"
            report += "| Version | Apps | Responses | Rate | Recommendation |\n"
            report += "|---------|------|-----------|------|----------------|\n"

            sorted_versions = sorted(metrics.by_resume_version.items(),
                                   key=lambda x: x[1].response_rate, reverse=True)

            for version, m in sorted_versions:
                rec = ""
                if m.mature_applications >= max(self.min_sample_size, 30):
                    if m.response_rate >= 10.0:
                        rec = "✅ Primary"
                    elif m.response_rate < 4.0:
                        rec = "❌ Retire"

                report += f"| {version} | {m.total_applications} | {m.responses} | {m.response_rate:.1f}% | {rec} |\n"

        # Conversion funnel
        report += "\n## Conversion Funnel\n\n"
        report += f"```\nApplied ({metrics.total_applications})"
        report += f" → Responded ({metrics.responses})"
        report += f" → Screened ({metrics.screens})"
        report += f" → Interviewed ({metrics.interviews})"
        report += f" → Offer ({metrics.offers})\n"
        report += f"  100%"
        report += f"          {metrics.response_rate:.1f}%"
        report += f"              {(metrics.screens/metrics.total_applications*100) if metrics.total_applications > 0 else 0:.1f}%"
        report += f"                {metrics.interview_rate:.1f}%"
        report += f"           {metrics.offer_rate:.1f}%\n```\n"

        # Time analysis
        if metrics.by_day_of_week:
            report += "\n## Time Analysis\n\n"
            best_days = sorted(metrics.by_day_of_week.items(),
                             key=lambda x: x[1].response_rate, reverse=True)[:2]
            worst_days = sorted(metrics.by_day_of_week.items(),
                              key=lambda x: x[1].response_rate)[:2]

            if best_days and best_days[0][1].total_applications >= 5:
                report += f"- **Best days to apply:** {', '.join(f'{day} ({m.response_rate:.0f}%)' for day, m in best_days)}\n"
            if worst_days and worst_days[0][1].total_applications >= 5:
                report += f"- **Worst days:** {', '.join(f'{day} ({m.response_rate:.0f}%)' for day, m in worst_days)}\n"

            if metrics.avg_time_to_response:
                report += f"- **Average time-to-response:** {metrics.avg_time_to_response:.1f} days\n"

        # Recommendations
        report += "\n## Actionable Recommendations\n\n"

        info = [r for r in recommendations if r['priority'] == 'INFO']
        medium = [r for r in recommendations if r['priority'] == 'MEDIUM']
        urgent = [r for r in recommendations if r['priority'] == 'URGENT']
        high = [r for r in recommendations if r['priority'] == 'HIGH']
        success = [r for r in recommendations if r['priority'] == 'SUCCESS']

        if info:
            report += "### ℹ️ NOTE\n"
            for rec in info:
                report += f"- **{rec['action']}**\n  - {rec['details']}\n\n"

        if urgent:
            report += "### ⚠️ URGENT (Do This Week)\n"
            for i, rec in enumerate(urgent, 1):
                report += f"{i}. **{rec['action']}**\n"
                report += f"   - {rec['details']}\n\n"

        if high:
            report += "### 🔺 HIGH PRIORITY\n"
            for i, rec in enumerate(high, 1):
                report += f"{i}. **{rec['action']}**\n"
                report += f"   - {rec['details']}\n\n"

        # FIX: MEDIUM recommendations were generated but never printed
        if medium:
            report += "### MEDIUM\n"
            for i, rec in enumerate(medium, 1):
                report += f"{i}. **{rec['action']}**\n   - {rec['details']}\n\n"

        if success:
            report += "### ✅ WHAT'S WORKING\n"
            for i, rec in enumerate(success, 1):
                report += f"{i}. {rec['action']}\n"
                report += f"   - {rec['details']}\n\n"

        # Pipeline health
        active = sum(1 for a in applications if a.stage != 1 and a.status not in ['ghosted', 'no_response', 'withdrawn'])
        report += f"\n## Pipeline Health\n\n"
        report += f"- **Active opportunities:** {active}\n"
        report += f"- **Need for 1 offer:** 3x interviews (benchmark)\n"
        report += f"- **Current interviews:** {metrics.interviews}\n"

        if metrics.interviews >= 3:
            report += f"- **Expected offers:** 1-2 ✅ Pipeline is healthy\n"
        else:
            report += f"- ⚠️ Need more interviews - increase application volume\n"

        report += "\n---\n"
        report += "*Track your next 25-50 applications and re-run this analysis to measure improvement.*\n"

        return report

    def save_analytics(self, metrics: Metrics, recommendations: List[Dict[str, str]]):
        """Save computed metrics to analytics.yaml"""
        data = {
            'last_updated': datetime.now().isoformat(),
            'metrics': {
                'total_applications': metrics.total_applications,
                'response_rate': round(metrics.response_rate, 2),
                'interview_rate': round(metrics.interview_rate, 2),
                'offer_rate': round(metrics.offer_rate, 2),
                'avg_time_to_response_days': round(metrics.avg_time_to_response, 1) if metrics.avg_time_to_response else None,
            },
            'by_source': {
                source: {
                    'applications': m.total_applications,
                    'response_rate': round(m.response_rate, 2)
                }
                for source, m in metrics.by_source.items()
            },
            'by_resume_version': {
                version: {
                    'applications': m.total_applications,
                    'response_rate': round(m.response_rate, 2)
                }
                for version, m in metrics.by_resume_version.items()
            },
            'recommendations': recommendations
        }

        with open(self.analytics_path, 'w') as f:
            yaml.dump(data, f, default_flow_style=False, sort_keys=False)

    def run_analysis(self, window_days: int = 30, write: bool = True) -> str:
        """Main entry point - run full analysis and generate report"""
        applications = self.parse_tracker()

        if not applications:
            return "No application data found in tracker. Apply to jobs first!"

        if len(applications) < 10:
            return f"Need at least 10 applications for meaningful analysis (found {len(applications)}). Keep applying!"

        metrics = self.compute_metrics(applications, window_days)
        recommendations = self.generate_recommendations(metrics, applications)
        report = self.generate_report(metrics, applications, recommendations, window_days)

        if not write:            # dry run: print only, touch nothing
            return report

        # Save analytics
        self.save_analytics(metrics, recommendations)

        # Save report
        report_path = self.local_dir / f"analytics_report_{datetime.now().strftime('%Y-%m-%d')}.md"
        with open(report_path, 'w') as f:
            f.write(report)

        return report


def main():
    """CLI entry point"""
    import argparse

    parser = argparse.ArgumentParser(description='Analyze job search performance')
    parser.add_argument('--local-dir', default='local', help='Path to local data directory')
    parser.add_argument('--window-days', type=int, default=30, help='Analysis window in days')
    parser.add_argument('--tracker', help='Tracker markdown (default: <local-dir>/tracker.md)')
    parser.add_argument('--min-age-days', type=int, default=14,
                        help='Ignore applications younger than this when computing rates')
    parser.add_argument('--min-sample', type=int, default=20,
                        help='Applications needed before STOP/RETIRE/INCREASE advice')
    parser.add_argument('--dry-run', action='store_true',
                        help='Print the report only; do not write analytics.yaml or the report file')

    args = parser.parse_args()

    engine = AnalyticsEngine(Path(args.local_dir), args.tracker)
    engine.min_age_days = args.min_age_days
    engine.min_sample_size = args.min_sample
    report = engine.run_analysis(args.window_days, write=not args.dry_run)

    print(report)


if __name__ == '__main__':
    main()

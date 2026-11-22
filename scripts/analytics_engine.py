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
        if self.response_date and self.applied_date:
            return (self.response_date - self.applied_date).total_seconds() / 86400
        return None

    @property
    def has_response(self) -> bool:
        return self.status not in ["applied", "ghosted", "no_response"]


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

    by_source: Dict[str, 'Metrics'] = field(default_factory=dict)
    by_resume_version: Dict[str, 'Metrics'] = field(default_factory=dict)
    by_role_type: Dict[str, 'Metrics'] = field(default_factory=dict)
    by_day_of_week: Dict[str, 'Metrics'] = field(default_factory=dict)


class AnalyticsEngine:
    """Main analytics computation engine"""

    def __init__(self, local_dir: Path):
        self.local_dir = Path(local_dir)
        self.tracker_path = self.local_dir / "tracker.md"
        self.analytics_path = self.local_dir / "analytics.yaml"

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
            if line.strip().startswith('|') and not line.strip().startswith('|--'):
                parts = [p.strip() for p in line.split('|')[1:-1]]

                if not in_table:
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
                            except:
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
                    except Exception as e:
                        # Skip malformed rows
                        continue

        return applications

    def _infer_role_type(self, role_title: str) -> str:
        """Classify role into type for analysis"""
        title_lower = role_title.lower()

        if any(kw in title_lower for kw in ['staff', 'principal', 'lead', 'head', 'director']):
            return 'leadership'
        if any(kw in title_lower for kw in ['senior', 'sr']):
            return 'senior'
        if any(kw in title_lower for kw in ['backend', 'infrastructure', 'platform', 'systems']):
            return 'backend'
        if any(kw in title_lower for kw in ['frontend', 'ui', 'react', 'web']):
            return 'frontend'
        if any(kw in title_lower for kw in ['full stack', 'fullstack']):
            return 'fullstack'
        if any(kw in title_lower for kw in ['ml', 'ai', 'machine learning', 'data scien']):
            return 'ml_ai'

        return 'general'

    def compute_metrics(self, applications: List[Application],
                       window_days: int = 30) -> Metrics:
        """Compute all metrics for given applications"""
        cutoff = datetime.now() - timedelta(days=window_days)
        recent_apps = [a for a in applications if a.applied_date >= cutoff]

        if not recent_apps:
            return Metrics()

        m = Metrics()
        m.total_applications = len(recent_apps)

        # Count by status
        for app in recent_apps:
            if app.has_response:
                m.responses += 1
            if app.status in ['screened', 'recruiter_screen']:
                m.screens += 1
            if app.status in ['interview', 'interviewing', 'final_interview']:
                m.interviews += 1
            if app.status in ['offer', 'accepted']:
                m.offers += 1
            if app.status in ['rejected', 'declined']:
                m.rejections += 1

        # Calculate rates
        if m.total_applications > 0:
            m.response_rate = (m.responses / m.total_applications) * 100
            m.interview_rate = (m.interviews / m.total_applications) * 100

        if m.interviews > 0:
            m.offer_rate = (m.offers / m.interviews) * 100

        # Average time to response
        response_times = [a.time_to_response_days for a in recent_apps
                         if a.time_to_response_days is not None]
        if response_times:
            m.avg_time_to_response = sum(response_times) / len(response_times)

        # Breakdown by dimensions
        m.by_source = self._breakdown_by_field(recent_apps, 'source')
        m.by_resume_version = self._breakdown_by_field(recent_apps, 'resume_version')
        m.by_role_type = self._breakdown_by_field(recent_apps, 'role_type')
        m.by_day_of_week = self._breakdown_by_day_of_week(recent_apps)

        return m

    def _breakdown_by_field(self, apps: List[Application], field: str) -> Dict[str, Metrics]:
        """Group applications by field and compute metrics for each"""
        grouped = defaultdict(list)
        for app in apps:
            grouped[getattr(app, field)].append(app)

        result = {}
        for key, group_apps in grouped.items():
            m = Metrics()
            m.total_applications = len(group_apps)
            m.responses = sum(1 for a in group_apps if a.has_response)
            m.interviews = sum(1 for a in group_apps if 'interview' in a.status.lower())
            m.offers = sum(1 for a in group_apps if 'offer' in a.status.lower())

            if m.total_applications > 0:
                m.response_rate = (m.responses / m.total_applications) * 100
                m.interview_rate = (m.interviews / m.total_applications) * 100

            if m.interviews > 0:
                m.offer_rate = (m.offers / m.interviews) * 100

            result[key] = m

        return result

    def _breakdown_by_day_of_week(self, apps: List[Application]) -> Dict[str, Metrics]:
        """Analyze by day of week applied"""
        grouped = defaultdict(list)
        days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']

        for app in apps:
            day_name = days[app.applied_date.weekday()]
            grouped[day_name].append(app)

        return self._breakdown_by_field_from_groups(grouped)

    def _breakdown_by_field_from_groups(self, grouped: Dict[str, List[Application]]) -> Dict[str, Metrics]:
        """Helper to compute metrics for pre-grouped applications"""
        result = {}
        for key, group_apps in grouped.items():
            m = Metrics()
            m.total_applications = len(group_apps)
            m.responses = sum(1 for a in group_apps if a.has_response)
            m.interviews = sum(1 for a in group_apps if 'interview' in a.status.lower())

            if m.total_applications > 0:
                m.response_rate = (m.responses / m.total_applications) * 100
                m.interview_rate = (m.interviews / m.total_applications) * 100

            result[key] = m

        return result

    def generate_recommendations(self, metrics: Metrics,
                                applications: List[Application]) -> List[Dict[str, str]]:
        """Generate actionable recommendations based on metrics"""
        recs = []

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
            if m.total_applications >= 20 and m.response_rate < 2.0:
                recs.append({
                    'priority': 'URGENT',
                    'category': 'Source',
                    'action': f'STOP applying via {source} ({m.response_rate:.1f}% response rate)',
                    'details': f'{m.total_applications} applications with minimal response'
                })
            elif m.total_applications >= 10 and m.response_rate >= 15.0:
                recs.append({
                    'priority': 'HIGH',
                    'category': 'Source',
                    'action': f'INCREASE applications via {source} ({m.response_rate:.1f}% response)',
                    'details': 'This source is performing well - prioritize it'
                })

        # Resume version optimization
        for version, m in metrics.by_resume_version.items():
            if m.total_applications >= 30 and m.response_rate < 4.0:
                recs.append({
                    'priority': 'HIGH',
                    'category': 'Resume',
                    'action': f'RETIRE resume version {version} ({m.response_rate:.1f}% response)',
                    'details': 'This version is underperforming - create improved version'
                })
            elif m.total_applications >= 20 and m.response_rate >= 10.0:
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
        active_interviews = sum(1 for a in applications
                               if 'interview' in a.status.lower()
                               and a.status not in ['rejected', 'declined'])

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
        prev_metrics = self.compute_metrics(prev_apps, window_days=window_days) if prev_apps else Metrics()

        trend_response = metrics.response_rate - prev_metrics.response_rate if prev_metrics.total_applications > 0 else 0.0
        trend_arrow = "⬆" if trend_response > 1.0 else "⬇" if trend_response < -1.0 else "➡"

        report = f"""# Job Search Analytics Report
Generated: {end_date.strftime('%Y-%m-%d')}
Period: {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}

## Summary
- **Total Applications:** {metrics.total_applications}
- **Response Rate:** {metrics.response_rate:.1f}% {trend_arrow} ({trend_response:+.1f}% from last period)
- **Interview Rate:** {metrics.interview_rate:.1f}%
- **Offers:** {metrics.offers}
- **Active Interviews:** {sum(1 for a in applications if 'interview' in a.status.lower() and a.status not in ['rejected', 'declined'])}

## North Star Metric: Response Rate
**Current:** {metrics.response_rate:.1f}% (Target: 5-10%)
"""

        if metrics.response_rate >= 10.0:
            report += "✅ **EXCELLENT** - Well above target\n"
        elif metrics.response_rate >= 5.0:
            report += "✅ **STRONG** - Within target range\n"
        else:
            report += "❌ **NEEDS IMPROVEMENT** - Below target\n"

        report += f"\n**Trend:** {trend_arrow} {abs(trend_response):.1f}% from last period\n"

        # Performance by source
        report += "\n## Performance by Source\n\n"
        report += "| Source | Apps | Responses | Rate | Status |\n"
        report += "|--------|------|-----------|------|--------|\n"

        sorted_sources = sorted(metrics.by_source.items(),
                               key=lambda x: x[1].response_rate, reverse=True)

        for source, m in sorted_sources:
            status = ""
            if m.total_applications >= 20:
                if m.response_rate >= 15.0:
                    status = "⬆ INCREASE"
                elif m.response_rate < 2.0:
                    status = "❌ STOP"

            report += f"| {source} | {m.total_applications} | {m.responses} | {m.response_rate:.1f}% | {status} |\n"

        # Resume version performance
        if metrics.by_resume_version:
            report += "\n## Resume Version Performance\n\n"
            report += "| Version | Apps | Responses | Rate | Recommendation |\n"
            report += "|---------|------|-----------|------|----------------|\n"

            sorted_versions = sorted(metrics.by_resume_version.items(),
                                   key=lambda x: x[1].response_rate, reverse=True)

            for version, m in sorted_versions:
                rec = ""
                if m.total_applications >= 30:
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

        urgent = [r for r in recommendations if r['priority'] == 'URGENT']
        high = [r for r in recommendations if r['priority'] == 'HIGH']
        success = [r for r in recommendations if r['priority'] == 'SUCCESS']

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

        if success:
            report += "### ✅ WHAT'S WORKING\n"
            for i, rec in enumerate(success, 1):
                report += f"{i}. {rec['action']}\n"
                report += f"   - {rec['details']}\n\n"

        # Pipeline health
        active = sum(1 for a in applications if a.status not in ['rejected', 'declined', 'ghosted', 'no_response'])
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

    def run_analysis(self, window_days: int = 30) -> str:
        """Main entry point - run full analysis and generate report"""
        applications = self.parse_tracker()

        if not applications:
            return "No application data found in tracker. Apply to jobs first!"

        if len(applications) < 10:
            return f"Need at least 10 applications for meaningful analysis (found {len(applications)}). Keep applying!"

        metrics = self.compute_metrics(applications, window_days)
        recommendations = self.generate_recommendations(metrics, applications)
        report = self.generate_report(metrics, applications, recommendations, window_days)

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

    args = parser.parse_args()

    engine = AnalyticsEngine(Path(args.local_dir))
    report = engine.run_analysis(args.window_days)

    print(report)


if __name__ == '__main__':
    main()

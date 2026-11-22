# Error Recovery & Retry Logic

Robust error handling and automatic recovery for job application automation.

## Retry Strategy

### Exponential Backoff

Retry failed operations with increasing delays:

```python
retry_delays = [1h, 2h, 4h, 8h, 24h]  # For failed applications
max_retries = 5
```

**When to retry:**

- Network timeouts
- Temporary API errors (500, 502, 503)
- Rate limit errors (429)
- Temporary file system errors

**When NOT to retry:**

- Authentication failures (401, 403)
- Not found errors (404)
- Validation errors (400)
- Permanent failures

### Retry Configuration

```yaml
error_recovery:
  max_retries: 5
  base_delay_seconds: 3600  # 1 hour
  max_delay_seconds: 86400  # 24 hours
  backoff_multiplier: 2
  retry_on_errors:
    - NetworkTimeout
    - TemporaryAPIError
    - RateLimitExceeded
  no_retry_errors:
    - AuthenticationFailed
    - ValidationError
    - ResourceNotFound
```

## Dead Letter Queue

Track permanently failed operations in `local/failed_applications.yaml`:

```yaml
failed_applications:
  - company: Acme Corp
    role: Senior SWE
    applied_date: 2025-01-15
    failed_at: 2025-01-15T14:30:00
    error_type: FormSubmissionTimeout
    error_message: "Form submission timeout after 30s"
    attempts: 5
    status: manual_review_required
    last_retry: 2025-01-16T14:30:00

  - company: Tech Startup
    role: Backend Engineer
    applied_date: 2025-01-16
    failed_at: 2025-01-16T10:00:00
    error_type: MissingRequiredField
    error_message: "Required field 'work_authorization' not found in form"
    attempts: 1
    status: needs_investigation
```

### Dead Letter Queue Management

**Review schedule:** Daily

**Actions:**

- **manual_review_required:** Owner reviews and decides
- **needs_investigation:** Debug why it failed
- **permanent_failure:** Skip this application
- **retry_later:** Will retry after cooldown

## Checkpoint & Resume

Save progress during long-running routines in `local/.routine_checkpoint.yaml`:

```yaml
routine: auto-apply-every-2h
started_at: 2025-01-15T14:00:00
last_checkpoint: 2025-01-15T14:28:00
last_successful_step: validate_applications
processed_jobs: 45
remaining_jobs: 25
current_job:
  company: Acme Corp
  role: Senior Engineer
  source: LinkedIn
  status: validating
completed_steps:
  - discover_new_jobs
  - filter_by_preferences
  - calculate_match_scores
  - validate_applications
remaining_steps:
  - fill_applications
  - track_submissions
  - generate_report
```

**Resume logic:**

1. Check for checkpoint file
2. If exists and < 1 hour old: Resume from last step
3. If > 1 hour old: Start fresh (assume crashed)
4. Update checkpoint after each major step
5. Delete checkpoint when routine completes

## Health Checks

Run before each routine to verify system health:

```python
def check_connector_health():
    """Verify connectors before routine"""
    checks = {
        'email': test_imap_connection(),
        'browser': test_playwright_launch(),
        'vault': test_vault_connection(),
        'web_search': test_api_key()
    }

    failed = [name for name, ok in checks.items() if not ok]

    if failed:
        log(f"Health check failed: {', '.join(failed)}")
        return False

    return True
```

**Health check schedule:** Before each auto-apply routine

**On failure:**

- Skip routine
- Send notification to owner
- Retry health check in 1 hour
- If 3 consecutive failures: Pause all routines until manual intervention

## Automatic Recovery Strategies

### Network Errors

**Symptoms:** Connection timeout, DNS resolution failure, socket errors

**Recovery:**

- Wait exponential backoff (1h, 2h, 4h, 8h, 24h)
- Retry up to 5 times
- If all retries fail: Move to dead letter queue

### Rate Limit Errors

**Symptoms:** HTTP 429, "Too many requests", API quota exceeded

**Recovery:**

- Extract retry-after header if available
- If no header: Wait 1 hour
- Pause routine temporarily
- Resume after cooldown period
- Reduce request rate on next run

### Form Errors

**Symptoms:** Form submission timeout, missing fields, validation errors

**Recovery:**

- Save application state
- Capture screenshot if browser automation
- Flag for manual review
- Do NOT retry automatically (may be permanent issue)

### Connector Failures

**Symptoms:** Email server down, browser won't launch, vault CLI not responding

**Recovery:**

- Try backup method if available (e.g., email → SMS for notifications)
- If no backup: Skip dependent steps
- Continue with other parts of routine
- Send alert to owner

## Circuit Breaker Pattern

Prevent cascading failures by temporarily disabling failing components:

```yaml
circuit_breaker:
  email_connector:
    state: closed  # closed, open, half_open
    failure_count: 0
    failure_threshold: 5
    timeout_seconds: 300  # 5 minutes
    last_failure: null

  job_board_api:
    state: open  # Circuit is open (disabled)
    failure_count: 7
    failure_threshold: 5
    timeout_seconds: 300
    last_failure: 2025-01-15T14:30:00
    next_retry: 2025-01-15T14:35:00
```

**States:**

- **Closed:** Normal operation
- **Open:** Temporarily disabled after threshold failures
- **Half-open:** Testing if service recovered

**Flow:**

1. Component fails → Increment failure_count
2. If failure_count >= threshold → Set state to open
3. Wait timeout_seconds
4. Set state to half_open
5. Try one request
6. If success → Reset to closed
7. If failure → Back to open with longer timeout

## Monitoring & Alerts

### Error Metrics

Track in `local/error_metrics.yaml`:

```yaml
error_metrics:
  last_24h:
    total_errors: 12
    network_errors: 5
    rate_limit_errors: 3
    form_errors: 2
    connector_failures: 2

  by_type:
    NetworkTimeout: 5
    RateLimitExceeded: 3
    FormSubmissionFailed: 2
    VaultConnectionError: 2

  failed_applications: 4
  recovered_applications: 8  # Succeeded after retry
  dead_letter_queue_size: 4
```

### Alert Thresholds

**High priority** (notify immediately):

- 3+ health check failures in a row
- Dead letter queue > 10 items
- Error rate > 20% of total operations

**Medium priority** (daily digest):

- 5+ errors in 24h
- Circuit breaker opened
- Recovery rate < 50%

**Low priority** (weekly summary):

- Error trends
- Most common error types
- Recovery statistics

## Recovery Statistics

Track recovery effectiveness:

```yaml
recovery_stats:
  total_failures: 100
  recovered_via_retry: 75  # 75% success
  manual_intervention: 15  # 15% required owner
  permanent_failures: 10   # 10% couldn't be fixed

  avg_retries_to_success: 1.8
  avg_time_to_recovery: 4.5h
  most_common_recovery: exponential_backoff
```

## Best Practices

1. **Always checkpoint long operations** - Save progress every 5-10 items processed
2. **Fail fast on permanent errors** - Don't retry authentication failures
3. **Log extensively** - Every error should be logged with context
4. **Monitor trends** - Track error rates over time
5. **Test recovery logic** - Regularly test failure scenarios
6. **Notify on anomalies** - Alert owner when error rate spikes
7. **Document manual procedures** - Clear steps for owner intervention
8. **Graceful degradation** - Continue with partial functionality if possible

## Owner Manual Intervention

When manual intervention is required:

1. **Review dead letter queue:** `cat local/failed_applications.yaml`
2. **Check error logs:** `tail -100 local/error.log`
3. **Inspect checkpoint:** `cat local/.routine_checkpoint.yaml`
4. **Run health checks:** `python scripts/health_check.py`
5. **Decide action:**
   - Retry application manually
   - Skip permanently failed items
   - Fix root cause (e.g., update credentials)
   - Adjust retry configuration

## Testing Error Recovery

```bash
# Test network failure recovery
python scripts/test_recovery.py --scenario network_timeout

# Test rate limit recovery
python scripts/test_recovery.py --scenario rate_limit

# Test checkpoint resume
python scripts/test_recovery.py --scenario checkpoint_resume

# Test health checks
python scripts/health_check.py --verbose
```

---

**Last Updated:** 2025-01-20
**Review Schedule:** Quarterly

from prahari.context import context_matches, telemetry_gaps

ALERT = {"time": "2027-01-16T14:03:16+05:30", "title": "Password spray from external IP", "entities": {"user": ["b.chauhan"], "ip": ["203.0.113.101"], "host": []}}


def test_ticket_matches_ip_and_window():
    ctx = {"change_tickets": [{"id": "CHG-1", "scope_ips": ["203.0.113.101"], "summary": "pentest", "window": "2027-01-16 13:03-17:03 IST"}]}
    m = context_matches(ctx, ALERT)
    assert len(m) == 1 and m[0]["id"] == "CHG-1" and m[0]["time_match"] is True and "203.0.113.101" in m[0]["entity_match"]


def test_ticket_outside_window_or_other_ip_is_not_cover():
    out = {"change_tickets": [{"id": "CHG-2", "scope_ips": ["203.0.113.101"], "window": "2027-01-16 20:00-22:00 IST"}]}
    assert context_matches(out, ALERT)[0]["time_match"] is False
    other = {"change_tickets": [{"id": "CHG-3", "scope_ips": ["198.51.100.9"], "window": "2027-01-16 13:03-17:03 IST"}]}
    assert context_matches(other, ALERT) == []


def test_travel_and_daily_window():
    ctx = {"hr_travel": [{"user": "b.chauhan", "destination": "Frankfurt", "from_date": "2027-01-15", "to_date": "2027-01-20", "ticket": "TRV-1"}],
           "change_tickets": [{"id": "CHG-4", "account": "b.chauhan", "window": "daily 14:00-14:30 IST"}]}
    m = {x["id"]: x for x in context_matches(ctx, ALERT)}
    assert m["TRV-1"]["time_match"] is True and m["CHG-4"]["time_match"] is True


def test_telemetry_gap_detection():
    assert telemetry_gaps({"notes": ["EDR agent on SUP-WS-39 has not reported since 2h before the login"]}, ALERT)
    assert telemetry_gaps({"notes": ["Proxy and DNS log forwarders were down 30 min before"]}, ALERT)
    assert telemetry_gaps({"notes": ["svc-backup normally runs from BKP-SRV-01 at 03:30"]}, ALERT) == []

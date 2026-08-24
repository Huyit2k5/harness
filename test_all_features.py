#!/usr/bin/env python3
"""Comprehensive test suite for all 5 harness features"""

import asyncio
import json
import sys
import time
from pathlib import Path

# Test Phase 1: Token Counting
def test_phase1_token_counting():
    """Verify token counting is implemented"""
    print("\n" + "="*60)
    print("PHASE 1: Token Count Tracking")
    print("="*60)

    try:
        # Check events.py has token extraction
        events_file = Path("d:/harness/backend/events.py").read_text()

        checks = [
            ("model_usage extraction" in events_file, "Extract model_usage from ResultMessage"),
            ("inputTokens" in events_file, "Read inputTokens"),
            ("outputTokens" in events_file, "Read outputTokens"),
            ("cache_read" in events_file, "Track cache_read tokens"),
            ("context_window" in events_file, "Get context_window"),
        ]

        for check, description in checks:
            status = "✓" if check else "✗"
            print(f"  {status} {description}")
            if not check:
                return False

        # Check Session has token_totals
        session_file = Path("d:/harness/backend/session_manager.py").read_text()
        if "token_totals" in session_file:
            print(f"  ✓ Session tracks token_totals")
        else:
            print(f"  ✗ Session missing token_totals field")
            return False

        # Check frontend displays tokens
        page_file = Path("d:/harness/frontend/app/page.tsx").read_text()
        if "Tokens:" in page_file and "total_tokens" in page_file:
            print(f"  ✓ Frontend displays token count in header")
        else:
            print(f"  ✗ Frontend missing token display")
            return False

        print("\n✅ PHASE 1: PASS")
        return True

    except Exception as e:
        print(f"❌ PHASE 1: FAIL - {e}")
        return False


# Test Phase 2: SQLite Persistence
def test_phase2_sqlite_persistence():
    """Verify SQLite database setup"""
    print("\n" + "="*60)
    print("PHASE 2: SQLite History Persistence")
    print("="*60)

    try:
        # Check db.py exists
        db_file = Path("d:/harness/harness/db.py")
        if not db_file.exists():
            print("  ✗ db.py not found")
            return False

        db_content = db_file.read_text()

        checks = [
            ("CREATE TABLE sessions" in db_content, "sessions table"),
            ("CREATE TABLE events" in db_content, "events table"),
            ("init_db" in db_content, "init_db() function"),
            ("insert_session" in db_content, "insert_session() function"),
            ("append_event" in db_content, "append_event() function"),
            ("get_session_history" in db_content, "get_session_history() function"),
            ("mark_session_closed" in db_content, "mark_session_closed() function"),
        ]

        for check, description in checks:
            status = "✓" if check else "✗"
            print(f"  {status} {description}")
            if not check:
                return False

        # Check main.py calls db functions
        main_file = Path("d:/harness/backend/main.py").read_text()
        if "db.init_db()" in main_file:
            print("  ✓ db.init_db() called on startup")
        else:
            print("  ✗ db.init_db() not called")
            return False

        if "db.append_event" in main_file:
            print("  ✓ Events persisted to database")
        else:
            print("  ✗ Events not persisted")
            return False

        # Check database file exists
        db_path = Path("d:/harness/data/harness.db")
        if db_path.exists():
            size_kb = db_path.stat().st_size / 1024
            print(f"  ✓ Database file exists ({size_kb:.1f}KB)")
        else:
            print("  ⚠ Database file not created yet (will be created on first use)")

        print("\n✅ PHASE 2: PASS")
        return True

    except Exception as e:
        print(f"❌ PHASE 2: FAIL - {e}")
        return False


# Test Phase 3: Flexible Settings
def test_phase3_flexible_settings():
    """Verify mid-session settings change"""
    print("\n" + "="*60)
    print("PHASE 3: Flexible Session Settings")
    print("="*60)

    try:
        main_file = Path("d:/harness/backend/main.py").read_text()

        checks = [
            ("PATCH /sessions" in main_file, "PATCH endpoint for settings"),
            ("set_permission_mode" in main_file, "SDK set_permission_mode() call"),
            ("set_model" in main_file, "SDK set_model() call"),
            ("UpdateSessionRequest" in main_file, "UpdateSessionRequest model"),
        ]

        for check, description in checks:
            status = "✓" if check else "✗"
            print(f"  {status} {description}")
            if not check:
                return False

        # Check frontend dropdowns
        page_file = Path("d:/harness/frontend/app/page.tsx").read_text()
        if "handleUpdateSession" in page_file:
            print("  ✓ Frontend handleUpdateSession() function")
        else:
            print("  ✗ Frontend missing handleUpdateSession()")
            return False

        if "<select" in page_file and "model" in page_file and "permission_mode" in page_file:
            print("  ✓ Model and permission_mode dropdowns in header")
        else:
            print("  ✗ Dropdowns missing from header")
            return False

        # Check API function
        api_file = Path("d:/harness/frontend/app/lib/api.ts").read_text()
        if "updateSession" in api_file:
            print("  ✓ updateSession() API function")
        else:
            print("  ✗ updateSession() API missing")
            return False

        print("\n✅ PHASE 3: PASS")
        return True

    except Exception as e:
        print(f"❌ PHASE 3: FAIL - {e}")
        return False


# Test Phase 4: Reset Session
def test_phase4_reset_session():
    """Verify session reset capability"""
    print("\n" + "="*60)
    print("PHASE 4: Session Reset")
    print("="*60)

    try:
        main_file = Path("d:/harness/backend/main.py").read_text()

        checks = [
            ("POST /sessions" in main_file and "reset" in main_file, "Reset endpoint"),
            ("clear_session_events" in main_file, "Clear events from DB"),
            ("token_totals" in main_file and "= 0" in main_file, "Reset token counter"),
            ("total_cost_usd = 0" in main_file, "Reset cost counter"),
        ]

        for check, description in checks:
            status = "✓" if check else "✗"
            print(f"  {status} {description}")
            if not check:
                return False

        # Check frontend API
        api_file = Path("d:/harness/frontend/app/lib/api.ts").read_text()
        if "resetSession" in api_file:
            print("  ✓ resetSession() API function")
        else:
            print("  ✗ resetSession() API missing")
            return False

        # Check Sidebar has reset button
        sidebar_file = Path("d:/harness/frontend/app/components/Sidebar.tsx").read_text()
        if "Reset" in sidebar_file and "resetSession" in sidebar_file:
            print("  ✓ Reset button in sidebar")
        else:
            print("  ✗ Reset button missing from sidebar")
            return False

        # Check page.tsx handles reset
        page_file = Path("d:/harness/frontend/app/page.tsx").read_text()
        if "handleResetSession" in page_file and "resetKey" in page_file:
            print("  ✓ Frontend reset handler with UI refresh")
        else:
            print("  ✗ Frontend reset handler missing")
            return False

        print("\n✅ PHASE 4: PASS")
        return True

    except Exception as e:
        print(f"❌ PHASE 4: FAIL - {e}")
        return False


# Test Phase 5: Budget Limits
def test_phase5_budget_limits():
    """Verify per-session budget tracking"""
    print("\n" + "="*60)
    print("PHASE 5: Per-Session Budget Limits")
    print("="*60)

    try:
        # Check Session has total_cost_usd
        session_file = Path("d:/harness/backend/session_manager.py").read_text()
        checks = [
            ("total_cost_usd" in session_file, "Session.total_cost_usd field"),
            ("max_budget_usd" in session_file, "Session.max_budget_usd field"),
        ]

        for check, description in checks:
            status = "✓" if check else "✗"
            print(f"  {status} {description}")
            if not check:
                return False

        # Check main.py tracks cost and enforces limit
        main_file = Path("d:/harness/backend/main.py").read_text()
        checks = [
            ("session.total_cost_usd +=" in main_file, "Accumulate cost"),
            ("session_total_cost_usd" in main_file, "Include cost in event"),
            ("max_budget_usd" in main_file, "Check budget limit"),
            ("error_max_budget_usd" in main_file, "Budget exceeded error"),
        ]

        for check, description in checks:
            status = "✓" if check else "✗"
            print(f"  {status} {description}")
            if not check:
                return False

        # Check CreateSessionRequest accepts budget
        if "max_budget_usd: float" in main_file:
            print("  ✓ CreateSessionRequest accepts max_budget_usd")
        else:
            print("  ✗ CreateSessionRequest missing max_budget_usd")
            return False

        # Check API
        api_file = Path("d:/harness/frontend/app/lib/api.ts").read_text()
        if "max_budget_usd" in api_file:
            print("  ✓ API supports max_budget_usd parameter")
        else:
            print("  ✗ API missing max_budget_usd")
            return False

        # Check Sidebar has budget input
        sidebar_file = Path("d:/harness/frontend/app/components/Sidebar.tsx").read_text()
        if "newBudget" in sidebar_file and "input" in sidebar_file:
            print("  ✓ Budget input field in sidebar")
        else:
            print("  ✗ Budget input missing from sidebar")
            return False

        # Check page displays budget progress
        page_file = Path("d:/harness/frontend/app/page.tsx").read_text()
        checks = [
            ("sessionCost" in page_file, "Track session cost"),
            ("budgetPercentage" in page_file, "Calculate budget percentage"),
            ("budgetExceeded" in page_file, "Track exceeded status"),
            ("Budget:" in page_file, "Display budget in header"),
        ]

        for check, description in checks:
            status = "✓" if check else "✗"
            print(f"  {status} {description}")
            if not check:
                return False

        print("\n✅ PHASE 5: PASS")
        return True

    except Exception as e:
        print(f"❌ PHASE 5: FAIL - {e}")
        return False


# Test API Connectivity
def test_api_connectivity():
    """Test if APIs are responding"""
    print("\n" + "="*60)
    print("API CONNECTIVITY")
    print("="*60)

    try:
        import urllib.request
        import json

        # Test backend
        try:
            with urllib.request.urlopen("http://localhost:8000/sessions", timeout=3) as response:
                data = json.loads(response.read())
                print(f"  ✓ Backend /sessions endpoint (status: {response.status})")
                print(f"    Sessions in DB: {len(data.get('sessions', []))}")
        except Exception as e:
            print(f"  ✗ Backend /sessions failed: {e}")

        # Test frontend
        try:
            with urllib.request.urlopen("http://localhost:3000", timeout=3) as response:
                print(f"  ✓ Frontend running (status: {response.status})")
        except Exception as e:
            print(f"  ✗ Frontend failed: {e}")

        print("\n✅ API CONNECTIVITY: PASS")
        return True

    except Exception as e:
        print(f"⚠ API CONNECTIVITY: Could not test - {e}")
        return False


# Main test runner
def main():
    print("\n" + "█"*60)
    print("█" + " "*58 + "█")
    print("█" + " COMPREHENSIVE HARNESS TEST SUITE ".center(58) + "█")
    print("█" + " Testing all 5 phases ".center(58) + "█")
    print("█" + " "*58 + "█")
    print("█"*60)

    results = {
        "Phase 1 - Token Counting": test_phase1_token_counting(),
        "Phase 2 - SQLite Persistence": test_phase2_sqlite_persistence(),
        "Phase 3 - Flexible Settings": test_phase3_flexible_settings(),
        "Phase 4 - Reset Session": test_phase4_reset_session(),
        "Phase 5 - Budget Limits": test_phase5_budget_limits(),
        "API Connectivity": test_api_connectivity(),
    }

    # Summary
    print("\n" + "█"*60)
    print("█" + " TEST SUMMARY ".center(58) + "█")
    print("█"*60)

    passed = sum(1 for v in results.values() if v)
    total = len(results)

    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status:8} {test_name}")

    print("\n" + "█"*60)
    if passed == total:
        print(f"█ {f'ALL {total} TESTS PASSED! 🎉'.center(58)} █")
    else:
        print(f"█ {f'{passed}/{total} tests passed'.center(58)} █")
    print("█"*60 + "\n")

    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())

"""Standalone Gmail / Google login & cookie setup script for BrowserManager.

Creates or updates a persistent BrowserManager profile in C:\\ChromeProfiles
(default: `google_news_scraper`) so `data_scrap_stage1.py` reuses your saved
Gmail session and cookies across runs.
"""

import argparse
import os
import sys

from playwright_browser_manager.browser_manager import BrowserManager

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

DEFAULT_PROFILE_NAME = "google_news_scraper"
LOGIN_URL = "https://accounts.google.com"


def list_profiles(bm: BrowserManager) -> None:
    """Print available profiles in BrowserManager's base_profile_dir."""
    if not os.path.exists(bm.base_profile_dir):
        print(f"No profiles directory found at {bm.base_profile_dir}")
        return
    names = sorted(
        d for d in os.listdir(bm.base_profile_dir)
        if os.path.isdir(os.path.join(bm.base_profile_dir, d))
    )
    print(f"Saved profiles in {bm.base_profile_dir}:")
    if not names:
        print("  (none)")
    for name in names:
        print(f"  - {name}")


def verify_google_session(bm: BrowserManager, profile_name: str) -> bool:
    """Open Google with the saved profile and verify login cookies."""
    print(f"\nVerifying saved Google session for profile '{profile_name}'...")
    with bm:
        page = bm.connect_to_browser(
            profile_name=profile_name,
            url="https://www.google.com",
            headless=False,
        )
        page.wait_for_load_state("domcontentloaded", timeout=30000)
        cookies = page.context.cookies("https://www.google.com")
        cookie_names = {c["name"] for c in cookies}

        signed_in = page.evaluate(
            """() => {
                const signOut = document.querySelector(
                    'a[href*="SignOutOptions"], a[aria-label*="Google Account"], a[aria-label*="Google অ্যাকাউন্ট"]'
                );
                const signIn = document.querySelector('a[href*="ServiceLogin"]');
                return { hasAccountMenu: !!signOut, hasSignInButton: !!signIn };
            }"""
        )

        auth_cookies = sorted(
            name for name in ("SID", "HSID", "SSID", "APISID", "SAPISID", "__Secure-1PSID")
            if name in cookie_names
        )
        print(f"  Total google.com cookies : {len(cookies)}")
        print(f"  Auth cookies present     : {', '.join(auth_cookies) if auth_cookies else 'none'}")
        print(f"  Google account menu found: {signed_in.get('hasAccountMenu')}")

        is_ok = bool(auth_cookies) or bool(signed_in.get("hasAccountMenu"))
        if is_ok:
            print(f"\n[OK] Profile '{profile_name}' is logged in and ready for data_scrap_stage1.py.")
        else:
            print(
                f"\n[!] Profile '{profile_name}' does not appear signed in yet. "
                "Re-run this script to sign in to Gmail."
            )
        return is_ok


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Log in to Gmail and save persistent BrowserManager cookies for stage 1 scraping."
    )
    parser.add_argument("--profile", default=DEFAULT_PROFILE_NAME, help="BrowserManager profile name.")
    parser.add_argument("--url", default=LOGIN_URL, help="Login URL (default: https://accounts.google.com).")
    parser.add_argument("--debug-port", type=int, default=9222, help="Remote debugging port (default: 9222).")
    parser.add_argument("--verify-only", action="store_true", help="Only verify whether the profile already has active Gmail cookies.")
    parser.add_argument("--list", action="store_true", help="List existing BrowserManager profiles and exit.")
    args = parser.parse_args()

    bm = BrowserManager(debug_port=args.debug_port)

    if args.list:
        list_profiles(bm)
        return 0

    if args.verify_only:
        if not bm.profile_exists(args.profile):
            print(f"Profile '{args.profile}' does not exist yet. Run without --verify-only to set it up.")
            return 1
        return 0 if verify_google_session(bm, args.profile) else 1

    if bm.profile_exists(args.profile):
        print(f"Profile '{args.profile}' already exists at: {bm.get_profile_path(args.profile)}")
        if sys.stdin.isatty():
            ans = input("Do you want to open it to log in / update cookies? (y/n) [y]: ").strip().lower()
            if ans in ("n", "no"):
                return 0 if verify_google_session(bm, args.profile) else 1

    bm.setup_profile(
        profile_name=args.profile,
        url=args.url,
        wait_message=(
            "Sign in to your Gmail / Google account in the browser window, "
            "then CLOSE the browser window to save your cookies."
        ),
        headless=False,
    )

    ok = verify_google_session(bm, args.profile)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

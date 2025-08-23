import os
import time
import argparse
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager


def wait_click(driver, locator, timeout=20):
    return WebDriverWait(driver, timeout).until(EC.element_to_be_clickable(locator))


def safe_click(driver, by, value, tries=2, pause=1.0):
    for _ in range(tries):
        try:
            el = wait_click(driver, (by, value), timeout=6)
            el.click()
            return True
        except Exception:
            time.sleep(pause)
    return False


def newest_file_in(dirpath, after_epoch=0):
    files = list(Path(dirpath).glob("*"))
    files = [f for f in files if f.is_file() and f.stat().st_mtime >= after_epoch]
    return max(files, key=lambda p: p.stat().st_mtime) if files else None


def build_driver(download_dir: Path, headless: bool, user_data_dir: str = None, profile_dir: str = None):
    options = webdriver.ChromeOptions()
    prefs = {
        "download.default_directory": str(download_dir.resolve()),
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "safebrowsing.enabled": True,
    }
    options.add_experimental_option("prefs", prefs)
    options.add_argument("--start-maximized")
    options.add_argument("--disable-blink-features=AutomationControlled")
    if user_data_dir:
        options.add_argument(f"--user-data-dir={user_data_dir}")
    if profile_dir:
        options.add_argument(f"--profile-directory={profile_dir}")
    if headless:
        options.add_argument("--headless=new")
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=options)


def select_watchlist(driver, watchlist_name: str):
    # Open chart page
    driver.get("https://www.tradingview.com/chart/")
    WebDriverWait(driver, 60).until(EC.presence_of_element_located((By.TAG_NAME, "body")))
    time.sleep(3)

    # Click watchlist dropdown
    dropdown_xpath = "//div[contains(@class,'tv-side-toolbar')]//span[contains(@class,'name')]"
    dropdown = WebDriverWait(driver, 15).until(EC.element_to_be_clickable((By.XPATH, dropdown_xpath)))
    dropdown.click()
    time.sleep(1)

    # Select specific watchlist
    option_xpath = f"//div[contains(@role,'listbox')]//span[normalize-space()='{watchlist_name}']"
    option = WebDriverWait(driver, 15).until(EC.element_to_be_clickable((By.XPATH, option_xpath)))
    option.click()
    time.sleep(1)


def export_watchlist(driver, download_dir: Path):
    # Open Advanced View
    safe_click(driver, By.XPATH, "//span[normalize-space()='Advanced view']")
    time.sleep(1)

    # Click Export list
    safe_click(driver, By.XPATH, "//span[normalize-space()='Export list']")
    print("Clicked Export List, waiting for file...")

    # Wait for download
    t0 = time.time()
    for _ in range(60):
        f = newest_file_in(download_dir, after_epoch=t0)
        if f and f.suffix.lower() in [".txt", ".csv"]:
            print(f"✅ Exported: {f}")
            return f
        time.sleep(1)
    print("❌ Timed out waiting for export file")
    return None


def main():
    parser = argparse.ArgumentParser(description="Export a TradingView watchlist using Selenium.")
    parser.add_argument("--watchlist-name", required=True, help="Exact name of the TradingView watchlist to export")
    parser.add_argument("--download-dir", default="tv_exports", help="Folder to save exported file")
    parser.add_argument("--headless", action="store_true", help="Run Chrome headless")
    parser.add_argument("--user-data-dir", required=True, help="Path to Chrome User Data directory")
    parser.add_argument("--profile-directory", required=True, help="Profile directory (e.g., 'Default', 'Profile 1')")
    args = parser.parse_args()

    dl_dir = Path(args.download_dir).expanduser().resolve()
    dl_dir.mkdir(parents=True, exist_ok=True)

    driver = build_driver(dl_dir, headless=args.headless,
                          user_data_dir=args.user_data_dir,
                          profile_dir=args.profile_directory)

    try:
        select_watchlist(driver, args.watchlist_name)
        export_watchlist(driver, dl_dir)
    finally:
        time.sleep(3)
        driver.quit()


if __name__ == "__main__":
    main()

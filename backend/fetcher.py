import re
import requests
import cloudscraper
import time
import os
from bs4 import BeautifulSoup
from scrapfly import ScrapflyClient, ScrapeConfig

class PageFetcher:
    def __init__(self):
        self.scraper = cloudscraper.create_scraper()
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def fetch(self, url, max_retries=3):
        """Fetch HTML with fallback strategies"""
        
        # Strategy 1: Regular requests
        try:
            response = self.session.get(url, timeout=10)
            html = response.text
            # Если страница успешная и не требует JS — возвращаем
            if self._is_success(html) and not self._requires_javascript(html):
                return html, 'requests'
            else:
                print("DEBUG: Requests got non-product page or requires JS")
        except Exception as e:
            print(f"Requests failed: {e}")
        
        # Strategy 2: Cloudscraper (bypass Cloudflare)
        try:
            response = self.scraper.get(url, timeout=15)
            html = response.text
            if self._is_success(html) and not self._requires_javascript(html):
                return html, 'cloudscraper'
            else:
                print("DEBUG: Cloudscraper got non-product page or requires JS")
        except Exception as e:
            print(f"Cloudscraper failed: {e}")
        
        # Strategy 3: Playwright (browser)
        print(f"DEBUG: Trying playwright for {url}...")
        try:
            html = self._fetch_with_playwright(url)
            if html and self._is_success(html):
                print("DEBUG: Playwright success")
                return html, 'playwright'
            else:
                print("DEBUG: Playwright returned non-product page")
        except Exception as e:
            print(f"Playwright failed: {e}")
        
        # Strategy 4: Playwright + Stealth (masked browser)
        print(f"DEBUG: Trying stealth for {url}...")
        try:
            html = self._fetch_with_stealth(url)
            if html and self._is_success(html):
                print("DEBUG: Stealth success")
                return html, 'stealth'
            else:
                print("DEBUG: Stealth returned non-product page")
        except Exception as e:
            print(f"Stealth failed: {e}")

        # Strategy 5: Scrapfly
        print("DEBUG: Trying Scrapfly...")
        try:
            html = self._fetch_with_scrapfly(url)
            if html and self._is_success(html):
                print("DEBUG: Scrapfly success")
                return html, 'scrapfly'
        except Exception as e:
            print(f"Scrapfly failed: {e}")
        
        return None, None
    
    def _requires_javascript(self, html):
        """Check if page requires JavaScript to render"""
        indicators = [
            'JavaScript is disabled',
            'Oops! JavaScript is disabled',
            'Enable JavaScript',
            'This page requires JavaScript',
            '<noscript>',
            'Your browser does not support JavaScript'
        ]
        for indicator in indicators:
            if indicator in html:
                print(f"DEBUG: Found JS indicator '{indicator}'")
                return True
        return False
    
    def _fetch_with_playwright(self, url):
        """Fetch with regular playwright - with cookie banner handling"""
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                page = browser.new_page()
                page.goto(url, timeout=60000, wait_until='networkidle')
                
                # Ждем немного для загрузки баннера
                page.wait_for_timeout(2000)
                
                # Максимальное количество селекторов для закрытия баннеров
                close_selectors = [
                    # Estonian
                    'button:has-text("Nõustu")',
                    'button:has-text("Nõustu kõigiga")',
                    'button:has-text("Aktsepteeri")',
                    'button:has-text("Aktsepteerin")',
                    'button:has-text("Sulge")',
                    'button:has-text("OK")',
                    'button:has-text("Kinnita")',
                    'button:has-text("Luba")',
                    'button:has-text("Luban")',
                    'button:has-text("Jätka")',
                    
                    # Russian
                    'button:has-text("Принять")',
                    'button:has-text("Принимаю")',
                    'button:has-text("Согласен")',
                    'button:has-text("Закрыть")',
                    'button:has-text("OK")',
                    'button:has-text("Продолжить")',
                    'button:has-text("Разрешить")',
                    'button:has-text("Принять все")',
                    
                    # English
                    'button:has-text("Accept")',
                    'button:has-text("Accept All")',
                    'button:has-text("Accept Cookies")',
                    'button:has-text("I Accept")',
                    'button:has-text("Allow")',
                    'button:has-text("Allow All")',
                    'button:has-text("Close")',
                    'button:has-text("OK")',
                    'button:has-text("Continue")',
                    'button:has-text("Got it")',
                    'button:has-text("I understand")',
                    'button:has-text("Agree")',
                    'button:has-text("Agree and Continue")',
                    
                    # German
                    'button:has-text("Akzeptieren")',
                    'button:has-text("Zustimmen")',
                    'button:has-text("Schließen")',
                    'button:has-text("OK")',
                    
                    # French
                    'button:has-text("Accepter")',
                    'button:has-text("Fermer")',
                    
                    # Finnish
                    'button:has-text("Hyväksy")',
                    'button:has-text("Sulje")',
                    
                    # Swedish
                    'button:has-text("Acceptera")',
                    'button:has-text("Stäng")',
                    
                    # Generic classes and IDs
                    '.cookie-accept',
                    '.cookie-accept-all',
                    '.cookie-consent-accept',
                    '.gdpr-accept',
                    '.accept-cookies',
                    '.accept-cookie',
                    '.cookie-accept-button',
                    '.consent-accept',
                    '.consent-give',
                    '.cookies-accept',
                    '#cookie-accept',
                    '#cookie-accept-all',
                    '#accept-cookies',
                    '#accept-cookie',
                    '#cookies-accept',
                    '#gdpr-accept',
                    '#consent-accept',
                    '.cookie-bar button',
                    '.cookie-consent button',
                    '.cookie-notice button',
                    '.gdpr-cookie button',
                    '.consent-popup button',
                    '.cookie-banner button',
                    '.cookie-policy button',
                    'button.cookie-close',
                    'button.cookie-consent',
                    'button[id*="cookie-accept"]',
                    'button[class*="cookie-accept"]',
                    'button[class*="accept-cookie"]',
                    'a:has-text("Accept")',
                    'a:has-text("Nõustu")',
                    'a:has-text("Принять")',
                    '.btn-accept',
                    '.btn-allow',
                    '.btn-ok',
                    '.btn-primary:has-text("Accept")',
                    '.btn-primary:has-text("Nõustu")',
                    '.btn-primary:has-text("Принять")',
                ]
                
                # Пробуем все селекторы
                closed = False
                for selector in close_selectors:
                    try:
                        if page.locator(selector).count() > 0:
                            page.locator(selector).first.click()
                            page.wait_for_timeout(1000)
                            print(f"DEBUG: Closed cookie banner with selector: {selector}")
                            closed = True
                            break
                    except:
                        pass
                
                if not closed:
                    # Пробуем найти любую кнопку, которая может закрыть баннер
                    try:
                        buttons = page.locator('button:visible')
                        for i in range(buttons.count()):
                            text = buttons.nth(i).inner_text().lower()
                            accept_words = ['accept', 'nõustu', 'принять', 'agree', 'allow', 'ok', 'close', 'sulge', 'закрыть', 'akzeptieren', 'accepter', 'hyväksy']
                            if any(word in text for word in accept_words):
                                buttons.nth(i).click()
                                page.wait_for_timeout(1000)
                                print(f"DEBUG: Closed cookie banner with button text: {text}")
                                break
                    except:
                        pass
                
                # Дополнительная задержка после закрытия баннера
                page.wait_for_timeout(2000)
                
                html = page.content()
                browser.close()
                return html
        except Exception as e:
            print(f"Playwright error: {e}")
            return None
    
    def _fetch_with_stealth(self, url):
        """Fetch with playwright + stealth"""
        try:
            from playwright.sync_api import sync_playwright
            from playwright_stealth import stealth_sync
            
            with sync_playwright() as p:
                browser = p.chromium.launch(
                    headless=True,
                    args=['--disable-blink-features=AutomationControlled', '--no-sandbox']
                )
                context = browser.new_context(
                    viewport={'width': 1920, 'height': 1080},
                    user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0'
                )
                page = context.new_page()
                stealth_sync(page)
                page.goto(url, timeout=60000, wait_until='networkidle')
                page.wait_for_timeout(3000)
                html = page.content()
                browser.close()
                return html
        except Exception as e:
            print(f"Stealth error: {e}")
            return None
        
    def _fetch_with_scrapfly(self, url):
        """Fetch HTML using Scrapfly API - final resort"""
        try:
            from scrapfly import ScrapflyClient, ScrapeConfig
            import os
            
            api_key = os.getenv('SCRAPFLY_API_KEY')
            if not api_key:
                print("SCRAPFLY_API_KEY not set")
                return None
            
            print(f"Scrapfly: fetching {url}...")
            
            client = ScrapflyClient(key=api_key)
            
            result = client.scrape(ScrapeConfig(
                url=url,
                asp=True,                       # Anti Scraping Protection (обход Cloudflare)
                render_js=True,                 # Включаем браузер
                proxy_pool="public_residential_pool",  # Жилые прокси (мощнее)
                country="EE",                   # Эстония
                wait_for_selector="body",      # Ждем загрузки
            ))
            
            print("Scrapfly success")
            return result.content
            
        except Exception as e:
            print(f"Scrapfly error: {type(e).__name__}: {e}")
            return None
    
    def _is_success(self, html):
        """Check if HTML is real product page, not block page"""
        if not html:
            return False
        
        blocked_indicators = [
            'Just a moment...',
            'Access Denied',
            'Attention Required!',
            'cf-chl',
            'Cloudflare',
            'Enable JavaScript',
            'Performing security verification',
            'Oops! JavaScript is disabled'
        ]
        for indicator in blocked_indicators:
            if indicator in html:
                print(f"DEBUG: Found blocked indicator '{indicator}'")
                return False
        return True
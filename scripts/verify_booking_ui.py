# PURPOSE: Focused Chrome checks using mocked API responses: incomplete input, failed availability requests and successful recovery.
"""Check booking availability failure states in Chrome without a database/server."""
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parent.parent
script = (ROOT / 'static/js/booking.js').read_text()
markup = """<form id="booking-form"><input id="id_booking_date" type="date">
<input id="id_from_time" type="time"><input id="id_to_time" type="time">
<select id="id_slot"><option value="">Choose a space</option></select>
<button type="submit">Confirm booking</button></form>
<p id="availability-message"></p><p id="slot-help"></p><button id="retry-availability" type="button">Refresh</button><div id="booking-slots"></div>"""
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(channel='chrome', headless=True)
    page = browser.new_page()
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.route('**/fixture', lambda route: route.fulfill(body=markup + '<script>' + script + '</script>', content_type='text/html'))
    # Return a deterministic available slot from the mocked API route.
    def available(route):
        route.fulfill(json={'slots': [{'id': 1, 'slot': 'A-01', 'slot_no': '01', 'zone': 'A', 'status': 'AVAILABLE'}]})
    page.route('**/api/slots/**', available)
    page.goto('http://smart-campus-parking.test/fixture')
    page.locator('#id_booking_date').fill('2099-01-01')
    page.locator('#id_from_time').fill('10:00')
    page.locator('#id_to_time').fill('11:00')
    page.locator('#id_to_time').dispatch_event('change')
    expect(page.locator('#booking-slots button')).to_have_count(1)
    page.locator('#booking-slots button').click()
    expect(page.locator('#id_slot')).to_have_value('1')
    page.locator('#id_from_time').fill('')
    page.locator('#id_from_time').dispatch_event('change')
    expect(page.locator('#booking-slots button')).to_have_count(0)
    expect(page.locator('#id_slot')).to_have_value('')
    expect(page.locator('button[type="submit"]')).to_be_disabled()
    print('PASS: clearing a time removes stale slots and disables submission')
    page.locator('#id_from_time').fill('10:00')
    page.locator('#id_from_time').dispatch_event('change')
    expect(page.locator('#booking-slots button')).to_have_count(1)
    page.locator('#booking-slots button').click()
    page.unroute('**/api/slots/**')
    page.route('**/api/slots/**', lambda route: route.fulfill(status=500, json={'error': 'Availability unavailable'}))
    page.locator('#id_to_time').fill('12:00')
    page.locator('#id_to_time').dispatch_event('change')
    expect(page.locator('#availability-message')).to_have_text('Availability unavailable')
    expect(page.locator('#id_slot')).to_have_value('')
    expect(page.locator('button[type="submit"]')).to_be_disabled()
    print('PASS: API errors discard stale selection and disable submission')
    page.unroute('**/api/slots/**')
    page.route('**/api/slots/**', available)
    page.locator('#id_to_time').fill('13:00')
    page.locator('#id_to_time').dispatch_event('change')
    expect(page.locator('#booking-slots button')).to_have_count(1)
    expect(page.locator('button[type="submit"]')).to_be_enabled()
    page.unroute('**/api/slots/**')
    page.route('**/api/slots/**', lambda route: route.fulfill(json={'slots': []}))
    page.locator('#retry-availability').click()
    expect(page.locator('#id_slot')).to_be_disabled()
    expect(page.locator('#slot-help')).to_contain_text('No parking spaces have been configured')
    page.unroute('**/api/slots/**')
    page.route('**/api/slots/**', available)
    page.locator('#retry-availability').click()
    expect(page.locator('#id_slot')).to_be_enabled()
    page.locator('#id_slot').select_option('1')
    expect(page.locator('#booking-slots button')).to_have_attribute('aria-pressed', 'true')
    print('PASS: empty parking explains disabled select; refresh restores native dropdown selection')
    assert not errors, errors
    print('PASS: availability recovers after an error without JavaScript exceptions')
    browser.close()

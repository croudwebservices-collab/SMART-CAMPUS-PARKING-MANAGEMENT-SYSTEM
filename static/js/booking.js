// Booking form: load availability for a complete time window and select a space.
// The server rechecks ownership and conflicts when the booking is submitted.
const form = document.getElementById('booking-form');
const message = document.getElementById('availability-message');
const grid = document.getElementById('booking-slots');
const slotSelect = document.getElementById('id_slot');
const submitButton = form.querySelector('button[type="submit"]');
const slotHelp = document.getElementById('slot-help');
const retryButton = document.getElementById('retry-availability');
function showStatus(text) {
  message.textContent = text;
  if (slotHelp) slotHelp.textContent = text;
}
let generation = 0;
// Keep a map/deep-link selection only if the next successful response allows it.
let preferredSlot = slotSelect.value;

function clearAvailability(label = 'Choose date and times first') {
  // Never leave old choices usable while input is incomplete or a request fails.
  grid.replaceChildren();
  slotSelect.replaceChildren(new Option(label, ''));
  slotSelect.disabled = true;
  submitButton.disabled = true;
}

async function refreshSlots() {
  // A later request invalidates an earlier response, even if it arrives last.
  const version = ++generation;
  const params = new URLSearchParams();
  clearAvailability();
  for (const key of ['booking_date', 'from_time', 'to_time']) {
    const value = document.getElementById('id_' + key).value;
    if (!value) {
      showStatus('Enter a date, start and end time to see available spaces.');
      return;
    }
    params.set(key, value);
  }
  clearAvailability('Loading available spaces...');
  showStatus('Checking availability...');
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 10000);
  try {
    const response = await fetch((form.dataset.availabilityUrl || '/api/slots/') + '?' + params, {signal: controller.signal});
    if (response.redirected) throw new Error('Your session expired. Sign in again to choose a space.');
    if (!response.headers.get('content-type')?.includes('application/json')) throw new Error('Could not load spaces. Refresh availability and try again.');
    const data = await response.json();
    if (version !== generation) return;
    if (!response.ok) throw new Error(data.error || 'Could not load spaces.');
    if (!Array.isArray(data.slots)) throw new Error('Invalid availability response. Try again.');
    slotSelect.replaceChildren(new Option('Choose an available space', ''));
    let count = 0;
    for (const slot of data.slots) {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'parking-space slot-' + slot.status;
      button.disabled = slot.status !== 'AVAILABLE';
      // textContent keeps user-managed zone/slot names out of executable HTML.
      for (const [tag, text] of [['small', slot.zone], ['strong', slot.slot_no], ['span', slot.status.toLowerCase()]]) {
        const el = document.createElement(tag);
        el.textContent = text;
        button.append(el);
      }
      if (!button.disabled) {
        count++;
        slotSelect.add(new Option(slot.slot, slot.id));
        button.onclick = () => {
          slotSelect.value = slot.id;
          preferredSlot = slotSelect.value;
          highlight();
        };
      }
      button.dataset.id = slot.id;
      grid.append(button);
    }
    slotSelect.value = preferredSlot;
    preferredSlot = slotSelect.value;
    slotSelect.disabled = count === 0;
    submitButton.disabled = count === 0;
    highlight();
    if (!count) slotSelect.options[0].text = 'No spaces available for this time';
    showStatus(count ? count + ' spaces available. Open Slot or click a space below.' : (data.slots.length ? 'No spaces available for this time. Choose another date or time.' : 'No parking spaces have been configured. Please contact the administrator.'));
  } catch (error) {
    if (version === generation) {
      clearAvailability('Unavailable - refresh to retry');
      showStatus(error.name === 'AbortError' ? 'Availability timed out. Refresh to try again.' : error.message || 'Connection unavailable. Try again.');
    }
  } finally {
    clearTimeout(timeout);
  }
}

function highlight() {
  // Keep the dropdown, visual tile, and accessible pressed state in sync.
  grid.querySelectorAll('button').forEach(button => {
    const active = button.dataset.id === slotSelect.value;
    button.classList.toggle('selected', active);
    button.setAttribute('aria-pressed', String(active));
  });
}

for (const key of ['booking_date', 'from_time', 'to_time']) {
  const input = document.getElementById('id_' + key);
  input.addEventListener('input', refreshSlots);
  input.addEventListener('change', refreshSlots);
}
if (retryButton) retryButton.addEventListener('click', refreshSlots);
slotSelect.addEventListener('change', () => {
  preferredSlot = slotSelect.value;
  highlight();
});
refreshSlots();

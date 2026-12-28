/* A date-only picker whose display and week do not follow the browser's
 * region. Native date inputs ignore lang in Chromium and WebKit, so even an
 * English GB page can show month/day/year and a Sunday-first calendar. */
import { formatDate, formatDateLong, formatWith, WEEK_START, weekdayIndex } from './datetime.js';

const date = (y, m, d) => {
    const value = new Date(0);
    value.setFullYear(y, m, d);
    value.setHours(12, 0, 0, 0);
    return value;
};
const iso = value => [value.getFullYear().toString().padStart(4, '0'),
    String(value.getMonth() + 1).padStart(2, '0'), String(value.getDate()).padStart(2, '0')].join('-');

export function parseDate(text) {
    const parts = /^(\d{1,2})\.(\d{1,2})\.(\d{4})$/.exec(text.trim());
    if (!parts) return null;
    const [, d, m, y] = parts.map(Number);
    if (y < 1 || y > 9999) return null;
    const value = date(y, m - 1, d);
    return value.getFullYear() === y && value.getMonth() === m - 1 && value.getDate() === d ? value : null;
}

/* What a phone's number pad can type. iOS's decimal pad offers a comma for a
 * dot, and its numeric pad no separator at all, so a field takes digits and
 * places the dots by position: "15112026" reads 15.11.2026. A separator the
 * person types (",", "/", "-", " ") closes the field it follows ("1,3" reads
 * 1.3.). Deleting never puts back the dot just removed. */
export function typeDate(text, deleting = false) {
    const isoDate = /^(\d{4})-(\d{1,2})-(\d{1,2})$/.exec(text.trim());
    if (isoDate) return `${isoDate[3]}.${isoDate[2]}.${isoDate[1]}`;
    return typeFields(text, [2, 2, 4], '.', deleting);
}

/* The same for a 24-hour clock: "0830" reads 08:30. */
export function typeTime(text, deleting = false) {
    return typeFields(text, [2, 2], ':', deleting);
}

function typeFields(text, widths, mark, deleting) {
    const fields = [''];
    for (const c of text) {
        const at = fields.length - 1;
        if (c >= '0' && c <= '9') {
            if (fields[at].length < widths[at]) fields[at] += c;
            else if (at < widths.length - 1) fields.push(c);
        } else if (fields[at] && at < widths.length - 1) fields.push('');
    }
    const at = fields.length - 1;
    if (!deleting && at < widths.length - 1 && fields[at].length === widths[at]) fields.push('');
    return fields.join(mark);
}

/* Applies a typer to a text field as the person types; an edit in the middle
 * of the text is left alone so the caret does not jump. */
export function typeInto(input, typer) {
    input.addEventListener('input', event => {
        const raw = input.value;
        if (input.selectionStart !== raw.length) return;
        const typed = typer(raw, (event.inputType || '').startsWith('delete'));
        if (typed !== raw) input.value = typed;
    });
}

export function mountDatePicker(root, { lang, invalid }) {
    const input = root.querySelector('[data-date-display]');
    const wire = root.querySelector('input[type="hidden"]');
    const toggle = root.querySelector('[data-date-toggle]');
    const panel = root.querySelector('[data-date-calendar]');
    let view = new Date();
    const sync = () => {
        const selected = parseDate(input.value);
        input.setCustomValidity(input.value.trim() && !selected ? invalid : '');
        wire.value = selected ? iso(selected) : '';
    };
    const close = () => { panel.hidden = true; toggle.setAttribute('aria-expanded', 'false'); };
    const render = () => {
        const y = view.getFullYear(), m = view.getMonth();
        const first = date(y, m, 1), last = date(y, m + 1, 0);
        const selected = wire.value;
        const focusDay = selected.startsWith(iso(first).slice(0, 7)) ? selected : iso(first);
        const month = formatWith(first, lang(), { month: 'long', year: 'numeric' });
        panel.innerHTML = `<div class="date-calendar-nav">
            <button type="button" class="btn" data-month="-1" ${y === 1 && m === 0 ? 'disabled' : ''}
                aria-label="${formatWith(date(y, m - 1, 1), lang(), { month: 'long', year: 'numeric' })}">‹</button>
            <strong aria-live="polite">${month}</strong>
            <button type="button" class="btn" data-month="1" ${y === 9999 && m === 11 ? 'disabled' : ''}
                aria-label="${formatWith(date(y, m + 1, 1), lang(), { month: 'long', year: 'numeric' })}">›</button>
          </div>
          <div class="date-weekdays" aria-hidden="true">${Array.from({ length: 7 }, (_, i) =>
            `<span>${formatWith(date(2024, 0, 7 + WEEK_START + i), lang(), { weekday: 'short' })}</span>`).join('')}</div>
          <div class="date-days" role="group" aria-label="${month}">
            ${'<span aria-hidden="true"></span>'.repeat(weekdayIndex(first))}
            ${Array.from({ length: last.getDate() }, (_, i) => {
                const day = date(y, m, i + 1), key = iso(day);
                return `<button type="button" class="btn" data-day="${key}"
                    tabindex="${key === focusDay ? 0 : -1}" aria-pressed="${key === selected}"
                    aria-label="${formatDateLong(day, lang())}">${i + 1}</button>`;
            }).join('')}
          </div>`;
    };
    typeInto(input, typeDate);
    input.addEventListener('input', sync);
    input.addEventListener('blur', () => {
        sync();
        const selected = parseDate(input.value);
        if (selected) input.value = formatDate(selected, lang());
    });
    toggle.addEventListener('click', () => {
        if (!panel.hidden) { close(); return; }
        view = parseDate(input.value) || new Date();
        render();
        panel.hidden = false;
        toggle.setAttribute('aria-expanded', 'true');
        panel.querySelector('[tabindex="0"]').focus();
    });
    panel.addEventListener('click', event => {
        const button = event.target.closest('button');
        if (!button) return;
        if (button.dataset.month) {
            view = date(view.getFullYear(), view.getMonth() + Number(button.dataset.month), 1);
            render();
            panel.querySelector(`[data-month="${button.dataset.month}"]`).focus();
        } else if (button.dataset.day) {
            input.value = formatDate(new Date(button.dataset.day + 'T12:00:00'), lang());
            sync(); close(); toggle.focus();
        }
    });
    root.addEventListener('keydown', event => {
        if (event.key === 'Escape' && !panel.hidden) {
            event.preventDefault(); event.stopPropagation(); close(); toggle.focus(); return;
        }
        const button = event.target.closest('[data-day]');
        if (!button) return;
        const current = new Date(button.dataset.day + 'T12:00:00');
        const step = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7,
            Home: -weekdayIndex(current), End: 6 - weekdayIndex(current) }[event.key];
        if (step === undefined) return;
        event.preventDefault();
        const next = date(current.getFullYear(), current.getMonth(), current.getDate() + step);
        if (next.getFullYear() < 1 || next.getFullYear() > 9999) return;
        view = next; render(); panel.querySelector(`[data-day="${iso(next)}"]`).focus();
    });
    sync();
}

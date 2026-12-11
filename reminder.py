import os
import requests
from datetime import date, timedelta

BOT_TOKEN = os.environ['BOT_TOKEN']
CHAT_ID = os.environ['CHAT_ID']
API_URL = os.environ['API_URL'].rstrip('/')
API_KEY = os.environ['API_KEY']

def get_events():
    try:
        r = requests.get(f'{API_URL}/api/events',
                        headers={'X-API-Key': API_KEY},
                        timeout=60)
        if r.status_code != 200:
            print(f'API error: {r.status_code} - {r.text[:200]}')
            return []
        data = r.json()
        if isinstance(data, list):
            return data
        print(f'Unexpected response type: {type(data)}')
        return []
    except Exception as e:
        print(f'Error getting events: {e}')
        return []

def send(text):
    url = f'https://api.telegram.org/bot{BOT_TOKEN}/sendMessage'
    payload = {'chat_id': CHAT_ID, 'text': text, 'parse_mode': 'HTML'}
    try:
        r = requests.post(url, json=payload, timeout=30)
        if r.status_code != 200:
            print(f'Telegram error: {r.status_code} - {r.text[:200]}')
        else:
            print(f'Message sent to {CHAT_ID}')
    except Exception as e:
        print(f'Send error: {e}')

def pri_emoji(p):
    return {'Высокий': '🔺', 'Средний': '🔸', 'Низкий': '🔹'}.get(p, '•')

def esc(s):
    """Экранирование HTML-символов"""
    return str(s or '').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

def main():
    events = get_events()
    print(f'Got {len(events)} events')
    
    if not events:
        print('No events in database')
        return
    
    today = date.today()
    tomorrow = today + timedelta(1)
    today_str = today.isoformat()
    tom_str = tomorrow.isoformat()
    
    today_evs = [e for e in events if e.get('date') == today_str]
    tom_evs = [e for e in events if e.get('date') == tom_str]
    
    print(f'Today: {len(today_evs)}, Tomorrow: {len(tom_evs)}')
    
    if tom_evs:
        lines = [f"⚠️ <b>Завтра ({tomorrow.strftime('%d.%m')}):</b>\n"]
        for e in tom_evs:
            line = f"{pri_emoji(e.get('priority',''))} <b>{esc(e.get('title',''))}</b>"
            if e.get('time'): line += f"\n🕐 {esc(e['time'])}"
            if e.get('contact'): line += f"\n👤 {esc(e['contact'])}"
            lines.append(line)
        send('\n'.join(lines))
    
    if today_evs:
        lines = [f"🔴 <b>Сегодня ({today.strftime('%d.%m')}):</b>\n"]
        for e in today_evs:
            line = f"{pri_emoji(e.get('priority',''))} <b>{esc(e.get('title',''))}</b>"
            if e.get('time'): line += f"\n🕐 {esc(e['time'])}"
            if e.get('contact'): line += f"\n👤 {esc(e['contact'])}"
            if e.get('description'): line += f"\n📝 {esc(e['description'])}"
            lines.append(line)
        send('\n'.join(lines))
    
    if not today_evs and not tom_evs:
        print('No events for today/tomorrow — skipping notification')

if __name__ == '__main__':
    main()

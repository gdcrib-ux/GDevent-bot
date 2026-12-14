import os
import requests
import time
from datetime import date, timedelta

BOT_TOKEN = os.environ['BOT_TOKEN']
CHAT_ID = os.environ['CHAT_ID']
API_URL = os.environ['API_URL'].rstrip('/')
API_KEY = os.environ['API_KEY']

def wake_up_server():
    """Первый запрос чтобы разбудить Render"""
    try:
        print('Waking up server...')
        r = requests.get(f'{API_URL}/health', timeout=70)
        print(f'Health check: {r.status_code}')
        return r.status_code == 200
    except Exception as e:
        print(f'Wake up failed: {e}')
        return False

def get_events():
    """Получаем события с повторными попытками"""
    # Сначала будим сервер
    wake_up_server()
    
    # Даём время проснуться
    time.sleep(5)
    
    # 3 попытки получить данные
    for attempt in range(3):
        try:
            print(f'Attempt {attempt + 1}/3 to get events...')
            r = requests.get(
                f'{API_URL}/api/events',
                headers={'X-API-Key': API_KEY},
                timeout=70
            )
            print(f'Response status: {r.status_code}')
            data = r.json()
            if isinstance(data, list):
                print(f'Got {len(data)} events')
                return data
            print(f'Unexpected data type: {type(data)}')
        except Exception as e:
            print(f'Attempt {attempt + 1} failed: {e}')
            if attempt < 2:
                print('Waiting 10 seconds before retry...')
                time.sleep(10)
    
    print('All attempts failed, returning empty list')
    return []

def esc(text):
    """Экранирование для HTML"""
    return str(text or '').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

def send(text):
    """Отправка в Telegram с HTML"""
    url = f'https://api.telegram.org/bot{BOT_TOKEN}/sendMessage'
    payload = {
        'chat_id': CHAT_ID,
        'text': text,
        'parse_mode': 'HTML'
    }
    try:
        r = requests.post(url, json=payload, timeout=30)
        print(f'Telegram response: {r.status_code} - {r.text[:200]}')
        return r.status_code == 200
    except Exception as e:
        print(f'Send failed: {e}')
        return False

def pri_emoji(p):
    return {'Высокий': '🔺', 'Средний': '🔸', 'Низкий': '🔹'}.get(p, '•')

def main():
    print(f'Starting reminder at {date.today().isoformat()}')
    print(f'API URL: {API_URL}')
    print(f'Chat ID: {CHAT_ID}')
    
    events = get_events()
    
    if not events:
        print('No events found - nothing to send')
        return
    
    today = date.today()
    tomorrow = today + timedelta(1)
    today_str = today.isoformat()
    tom_str = tomorrow.isoformat()
    
    today_evs = [e for e in events if e.get('date') == today_str]
    tom_evs = [e for e in events if e.get('date') == tom_str]
    
    print(f'Today events: {len(today_evs)}')
    print(f'Tomorrow events: {len(tom_evs)}')
    
    # Уведомление о завтрашних событиях
    if tom_evs:
        lines = [f"⚠️ <b>Завтра ({tomorrow.strftime('%d.%m')}):</b>\n"]
        for e in tom_evs:
            line = f"{pri_emoji(e.get('priority',''))} <b>{esc(e.get('title',''))}</b>"
            if e.get('time'):
                line += f"\n🕐 {esc(e['time'])}"
            if e.get('contact'):
                line += f"\n👤 {esc(e['contact'])}"
            lines.append(line)
        text = '\n'.join(lines)
        print(f'Sending tomorrow notification: {len(text)} chars')
        send(text)
    
    # Уведомление о сегодняшних событиях
    if today_evs:
        lines = [f"🔴 <b>Сегодня ({today.strftime('%d.%m')}):</b>\n"]
        for e in today_evs:
            line = f"{pri_emoji(e.get('priority',''))} <b>{esc(e.get('title',''))}</b>"
            if e.get('time'):
                line += f"\n🕐 {esc(e['time'])}"
            if e.get('contact'):
                line += f"\n👤 {esc(e['contact'])}"
            if e.get('description'):
                line += f"\n📝 {esc(e['description'])}"
            lines.append(line)
        text = '\n'.join(lines)
        print(f'Sending today notification: {len(text)} chars')
        send(text)
    
    if not today_evs and not tom_evs:
        print('No events for today/tomorrow')

if __name__ == '__main__':
    main()

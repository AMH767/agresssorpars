from flask import Flask, render_template, request, jsonify, send_file
import pandas as pd
import io
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium_stealth import stealth
from time import sleep
import os
from datetime import datetime
import threading
import uuid
import concurrent.futures
from concurrent.futures import ThreadPoolExecutor
from bs4 import BeautifulSoup
import random

app = Flask(__name__)

# Глобальное хранилище задач
tasks = {}

def log_message(task_id, msg):
    timestamp = datetime.now().strftime("%H:%M:%S")
    full_msg = f"[{timestamp}] {msg}"
    print(full_msg)
    if task_id in tasks:
        tasks[task_id]['logs'].append(full_msg)
        if len(tasks[task_id]['logs']) > 200:
            tasks[task_id]['logs'].pop(0)

class YandexMapsParserMultiQuery:
    MOSCOW_DISTRICTS = [
        "Академический", "Алексеевский", "Алтуфьевский", "Арбат", "Аэропорт", "Бабушкинский", "Басманный", "Беговой", 
        "Бескудниковский", "Бибирево", "Бирюлёво Восточное", "Бирюлёво Западное", "Богородское", "Братеево", "Бутырский", 
        "Вешняки", "Внуково", "Войковский", "Выхино-Жулебино", "Гагаринский", "Головинский", "Гольяново", "Даниловский", 
        "Дегунино Восточное", "Дегунино Западное", "Дорогомилово", "Замоскворечье", "Зюзино", "Зябликово", "Ивановское", 
        "Измайлово", "Измайлово Восточное", "Измайлово Северное", "Капотня", "Коньково", "Коптево", "Косино-Ухтомский", 
        "Котловка", "Красносельский", "Крылатское", "Крюково", "Кузьминки", "Кунцево", "Куркино", "Левобережный", 
        "Лефортово", "Лианозово", "Ломоносовский", "Лосиноостровский", "Люблино", "Марфино", "Марьина Роща", "Марьино", 
        "Матушкино", "Медведково Северное", "Медведково Южное", "Метрогородок", "Мещанский", "Митино", "Можайский", 
        "Молжаниновский", "Москворечье-Saburovo", "Нагатино-Садовники", "Нагатинский Затон", "Нагорный", "Некрасовка", 
        "Нижегородский", "Новогиреево", "Новокосино", "Ново-Переделкино", "Обручевский", "Орехово-Борисово Северное", 
        "Орехово-Борисово Южное", "Останкинский", "Отрадное", "Очаково-Матвеевское", "Перово", "Печатники", "Покровское-Стрешнево", 
        "Преображенское", "Пресненский", "Проспект Вернадского", "Раменки", "Ростокино", "Рязанский", "Савёлки", "Савёловский", 
        "Свиблово", "Северный", "Сев. Бутово", "Юж. Бутово", "Сокол", "Соколиная Гора", "Сокольники", "Солнцево", "Старое Крюково", 
        "Строгино", "Таганский", "Тверской", "Текстильщики", "Тёплый Стан", "Тимирязевский", "Тропарёво-Никулино", "Тушино Северное", 
        "Тушино Южное", "Филёвский Парк", "Фили-Давыдково", "Хамовники", "Ховрино", "Хорошёво-Мнёвники", "Хорошёвский", "Царицыно", 
        "Черёмушки", "Чертаново Северное", "Чертаново Центральное", "Чертаново Южное", "Щукино", "Южнопортовый", "Якиманка", 
        "Ярославский", "Ясенево"
    ]

    CITY_CODES = {
        'москва': ('213', 'moscow', MOSCOW_DISTRICTS),
        'санкт-петербург': ('2', 'saint-petersburg', ["Центральный", "Адмиралтейский", "Василеостровский", "Выборгский", "Калининский", "Кировский", "Красногвардейский", "Московский", "Невский", "Петроградский", "Приморский", "Фрунзенский"]),
        'спб': ('2', 'saint-petersburg', ["Центральный", "Адмиралтейский", "Василеостровский", "Выборгский", "Калининский", "Кировский", "Красногвардейский", "Московский", "Невский", "Петроградский", "Приморский", "Фрунзенский"]),
        'новосибирск': ('65', 'novosibirsk', ["Центральный", "Ленинский", "Октябрьский"]),
        'екатеринбург': ('54', 'yekaterinburg', ["Центр", "Верх-Исетский", "Железнодорожный"]),
        'казань': ('43', 'kazan', ["Вахитовский", "Ново-Савиновский", "Советский"]),
    }
    
    def __init__(self, task_id, city, org_type, many):
        self.task_id = task_id
        self.city = city
        self.org_type = org_type
        self.many = many
        self.driver = None
        self.unique_links = set()
        self.max_workers = 15 # ДЛЯ МОЩНЫХ МАШИН (16GB RAM+)

    def create_driver(self):
        chrome_options = webdriver.ChromeOptions()
        chrome_options.add_argument("--headless=new")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--window-size=1200,800")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_argument("--disable-images")
        chrome_options.add_argument("--blink-settings=imagesEnabled=false")
        chrome_options.add_argument("--page-load-strategy=eager")
        chrome_options.add_argument("--disable-extensions")
        
        ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"
        chrome_options.add_argument(f"user-agent={ua}")
        
        try:
            driver = webdriver.Chrome(options=chrome_options)
            driver.set_page_load_timeout(15)
            stealth(driver,
                languages=["ru-RU", "ru"],
                vendor="Google Inc.",
                platform="Win32",
                webgl_vendor="Intel Inc.",
                renderer="Intel Iris OpenGL Engine",
                fix_hairline=True,
            )
            return driver
        except Exception as e:
            return None

    def init_driver(self):
        log_message(self.task_id, "🔧 Инициализация браузера для поиска...")
        self.driver = self.create_driver()

    def extract_links_with_js(self):
        js_code = """
        const links = Array.from(document.querySelectorAll('a[href*="/org/"]'))
            .map(a => a.href)
            .filter(href => href.includes('/org/') && /\\d+/.test(href))
            .map(href => href.split('?')[0]);
        return [...new Set(links)];
        """
        try:
            return self.driver.execute_script(js_code)
        except:
            return []

    def aggressive_scroll(self, target_count_for_this_query):
        try:
            js_aggressive_scroll = "const c = document.querySelector('.scroll__container'); if(c) c.scrollTop = c.scrollHeight; window.scrollBy(0, 2000);"
            last_count = 0
            no_change = 0
            for i in range(150): 
                self.driver.execute_script(js_aggressive_scroll)
                # sleep убран для Github Codespaces (мощный канал)
                current_links = self.extract_links_with_js()
                count = len(current_links)
                if count != last_count: no_change = 0
                else: no_change += 1
                if count >= target_count_for_this_query or no_change >= 20: break
                last_count = count
            return self.extract_links_with_js()
        except:
            return []

    def parse_organization_page_worker(self, url):
        driver = self.create_driver()
        if not driver: return None
        try:
            driver.get(url)
            try: WebDriverWait(driver, 1.5).until(EC.presence_of_element_located((By.CSS_SELECTOR, "h1")))
            except: pass
            html = driver.page_source
            soup = BeautifulSoup(html, 'lxml')
            data = {'url': url}
            title = soup.find('h1')
            data['name'] = title.get_text(strip=True) if title else 'N/A'
            addr = soup.select_one('.orgpage-header-view__address, .business-contacts-view__address')
            data['address'] = addr.get_text(strip=True) if addr else 'N/A'
            phones = [a['href'].replace('tel:', '') for a in soup.find_all('a', href=True) if a['href'].startswith('tel:')]
            data['phone'] = ', '.join(list(set(phones))) if phones else 'N/A'
            site = soup.select_one('.business-urls-view__link, .orgpage-header-view__site a')
            data['site'] = site['href'] if site and site.has_attr('href') else 'N/A'
            rate = soup.select_one('.business-rating-badge-view__rating, .orgpage-header-view__rating-value')
            data['rating'] = rate.get_text(strip=True) if rate else 'N/A'
            return data
        except:
            return {'name': 'N/A', 'address': 'N/A', 'phone': 'N/A', 'rating': 'N/A', 'site': 'N/A', 'url': url}
        finally:
            driver.quit()

    def run(self):
        try:
            self.init_driver()
            city_info = self.CITY_CODES.get(self.city.lower().strip(), ('213', 'moscow', []))
            queries = [f"{self.org_type} {self.city}"]
            if self.many > 150 and city_info[2]:
                for d in city_info[2]: queries.append(f"{self.org_type} {self.city} {d}")
            
            log_message(self.task_id, f"📡 Сбор ссылок...")
            for q in queries:
                if len(self.unique_links) >= self.many: break
                self.driver.get(f"https://yandex.ru/maps/{city_info[0]}/{city_info[1]}/search/{q}/")
                sleep(2)
                for link in self.aggressive_scroll(150):
                    self.unique_links.add(link)
                    if len(self.unique_links) >= self.many: break
            
            if self.driver: self.driver.quit()
            
            links = list(self.unique_links)[:self.many]
            log_message(self.task_id, f"🚀 Парсинг {len(links)} организаций в 15 потоков...")
            
            completed = 0
            with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                futures = [executor.submit(self.parse_organization_page_worker, url) for url in links]
                for f in concurrent.futures.as_completed(futures):
                    data = f.result()
                    if data: tasks[self.task_id]['results'].append({"id": completed + 1, **data})
                    completed += 1
                    if completed % 10 == 0: log_message(self.task_id, f"📦 Готово {completed}/{len(links)}")

            tasks[self.task_id]['status'] = 'completed'
            log_message(self.task_id, "✅ Успешно!")
        except Exception as e:
            log_message(self.task_id, f"❌ Ошибка: {e}")
            tasks[self.task_id]['status'] = 'error'

@app.route('/')
def index(): return render_template('index_v3.html')

@app.route('/parse', methods=['POST'])
def parse():
    data = request.json
    task_id = str(uuid.uuid4())
    tasks[task_id] = {'status': 'running', 'logs': [], 'results': [], 'requested': int(data.get('many', 10))}
    threading.Thread(target=YandexMapsParserMultiQuery(task_id, data.get('city'), data.get('org_type'), int(data.get('many', 10))).run).start()
    return jsonify({'task_id': task_id})

@app.route('/status/<task_id>')
def get_status(task_id): return jsonify(tasks[task_id])

@app.route('/download/<task_id>')
def download_excel(task_id):
    df = pd.DataFrame(tasks[task_id]['results'])
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer: df.to_excel(writer, index=False)
    output.seek(0)
    return send_file(output, mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', as_attachment=True, download_name="results.xlsx")

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)

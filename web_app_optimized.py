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
        "Молжаниновский", "Москворечье-Сабурово", "Нагатино-Садовники", "Нагатинский Затон", "Нагорный", "Некрасовка", 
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
        self.max_workers = 3 # Оптимально для ресурсов сервера Replit

    def create_driver(self):
        chrome_options = webdriver.ChromeOptions()
        chrome_options.add_argument("--headless=new")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--disable-browser-side-navigation")
        chrome_options.add_argument("--dns-prefetch-disable")
        chrome_options.add_argument("--single-process")
        chrome_options.add_argument("--window-size=1200,800")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_argument("--disable-images")
        chrome_options.add_argument("--blink-settings=imagesEnabled=false")
        
        ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"
        chrome_options.add_argument(f"user-agent={ua}")
        chrome_options.add_argument("--disable-extensions")
        chrome_options.add_argument("--disable-infobars")
        chrome_options.add_argument("--disable-notifications")
        chrome_options.add_argument("--page-load-strategy=eager") # Не ждем полной загрузки всех ресурсов
        
        try:
            driver = webdriver.Chrome(options=chrome_options)
            driver.set_page_load_timeout(20) 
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
            log_message(self.task_id, f"❌ Ошибка при создании драйвера: {e}")
            return None

    def init_driver(self):
        log_message(self.task_id, "🔧 Инициализация браузера для поиска...")
        self.driver = self.create_driver()

    def extract_links_with_js(self):
        js_code = """
        const links = Array.from(document.querySelectorAll('a[href*="/org/"]'))
            .map(a => a.href)
            .filter(href => {
                return href.includes('/org/') && /\\d+/.test(href);
            })
            .map(href => {
                let clean = href.split('?')[0];
                const match = clean.match(/.*\\/org\\/[^\\/]+\\/\\d+\\//);
                return match ? match[0] : clean;
            });
        return [...new Set(links)];
        """
        try:
            return self.driver.execute_script(js_code)
        except:
            return []

    def aggressive_scroll(self, target_count_for_this_query):
        try:
            js_aggressive_scroll = """
            const container = document.querySelector('.scroll__container');
            if (container) {
                container.scrollTop = container.scrollHeight;
                return true;
            }
            window.scrollBy(0, 2000);
            return false;
            """
            
            last_count = 0
            no_change_count = 0
            # Уменьшили паузы и увеличили количество проверок
            for i in range(150): 
                self.driver.execute_script(js_aggressive_scroll)
                # Убираем sleep для максимальной скорости скролла
                
                current_links = self.extract_links_with_js()
                current_count = len(current_links)
                
                if current_count != last_count:
                    no_change_count = 0
                else:
                    no_change_count += 1
                
                # Если собрали достаточно или долго нет изменений
                if current_count >= target_count_for_this_query or no_change_count >= 20:
                    break
                last_count = current_count
                
            return self.extract_links_with_js()
        except Exception as e:
            log_message(self.task_id, f"⚠️ Ошибка при прокрутке: {e}")
            return []

    def parse_organization_page_worker(self, url):
        # Эта функция будет работать в отдельном потоке
        # Создаем свой драйвер для каждого потока (или пул драйверов)
        # Для простоты создаем и закрываем, но для скорости лучше пул. 
        # Здесь используем простой подход: один драйвер на задачу, если use_pool, но создание драйвера дорогое.
        # Оптимизация: Передаем уже созданный драйвер? Нет, в потоках нельзя шарить драйвер.
        # Создание драйвера занимает время. Лучше парсить одним драйвером последовательно, но БЫСТРО?
        # Или держать пул из 2 драйверов.
        
        # Попробуем подход с requests? Яндекс банит requests.
        # Используем Selenium, но оптимизированный.
        
        driver = self.create_driver()
        if not driver:
            return None

        try:
            driver.get(url)
            # Ждем появления заголовка или телефона
            try:
                WebDriverWait(driver, 5).until( 
                    EC.presence_of_element_located((By.CSS_SELECTOR, "h1"))
                )
            except:
                pass 

            html = driver.page_source
            soup = BeautifulSoup(html, 'lxml')
            
            data = {}
            
            # Название
            title_el = soup.find('h1', class_='orgpage-header-view__header') or \
                       soup.find('div', class_='card-title-view__title') or \
                       soup.find('h1')
            data['name'] = title_el.get_text(strip=True) if title_el else 'N/A'
            
            # Адрес
            address_el = soup.find('div', class_='orgpage-header-view__address') or \
                         soup.find('div', class_='business-contacts-view__address') or \
                         soup.find('div', class_='card-address-view__address') or \
                         soup.find(lambda tag: tag.name == 'a' and 'address' in str(tag.get('class', '')))
            data['address'] = address_el.get_text(strip=True) if address_el else 'N/A'
            
            # Телефон
            phones = []
            for a in soup.find_all('a', href=True):
                if a['href'].startswith('tel:'):
                    phones.append(a.get_text(strip=True))
            
            # Доп. поиск телефонов по классам
            if not phones:
                 phone_divs = soup.select('.orgpage-phones-view__phone-number, .business-contacts-view__phone-number')
                 for p in phone_divs:
                     phones.append(p.get_text(strip=True))
            
            data['phone'] = ', '.join(list(set(phones))) if phones else 'N/A'
            
            # Сайт
            site_el = soup.select_one('.business-urls-view__link') or \
                      soup.select_one('.orgpage-header-view__site a') or \
                      soup.find('a', attrs={'aria-label': 'Сайт'})
                      
            if site_el:
                data['site'] = site_el.get('href') or site_el.get_text(strip=True)
            else:
                data['site'] = 'N/A'
            
            # Рейтинг
            rating_el = soup.select_one('.business-rating-badge-view__rating') or \
                        soup.select_one('.orgpage-header-view__rating-value')
            data['rating'] = rating_el.get_text(strip=True) if rating_el else 'N/A'
            
            data['url'] = url
            return data

        except Exception as e:
            # log_message(self.task_id, f"Ошибка парсинга {url}: {e}")
            return {'name': 'N/A', 'address': 'N/A', 'phone': 'N/A', 'rating': 'N/A', 'site': 'N/A', 'url': url}
        finally:
            driver.quit()

    def run(self):
        try:
            self.init_driver()
            city_lower = self.city.lower().strip()
            city_info = self.CITY_CODES.get(city_lower, ('213', 'moscow', []))
            
            queries = [f"{self.org_type} {self.city}"]
            if self.many > 150 and city_info[2]:
                log_message(self.task_id, f"💡 Запрос > 150. Включаю режим глубокого обхода (по районам)...")
                for district in city_info[2]:
                    queries.append(f"{self.org_type} {self.city} {district}")
            
            log_message(self.task_id, f"🔎 Всего запланировано поисковых запросов: {len(queries)}")
            
            # 1. Сбор ссылок (один поток, так как нужен браузер с историей/куками иногда, но тут просто поиск)
            for q_idx, query in enumerate(queries):
                if len(self.unique_links) >= self.many:
                    break
                
                log_message(self.task_id, f"📡 Поиск [{q_idx+1}/{len(queries)}]: {query}")
                search_url = f"https://yandex.ru/maps/{city_info[0]}/{city_info[1]}/search/{query}/"
                
                try:
                    self.driver.get(search_url)
                    # Ждем загрузки списка
                    try:
                        WebDriverWait(self.driver, 5).until(
                            EC.presence_of_element_located((By.CLASS_NAME, "search-list-view__list")) 
                        )
                    except:
                        sleep(2)

                    found_links = self.aggressive_scroll(100) # скроллим
                    
                    new_links_count = 0
                    for link in found_links:
                        if link not in self.unique_links:
                            self.unique_links.add(link)
                            new_links_count += 1
                            if len(self.unique_links) >= self.many:
                                break
                    
                    log_message(self.task_id, f"➕ Найдено {new_links_count} новых. Итого: {len(self.unique_links)}")
                except Exception as e:
                    log_message(self.task_id, f"Ошибка поиска: {e}")

            # Закрываем основной браузер, он больше не нужен
            if self.driver:
                self.driver.quit()
                self.driver = None

            final_links = list(self.unique_links)[:self.many]
            log_message(self.task_id, f"🚀 Парсинг деталей {len(final_links)} организаций в {self.max_workers} потока(ов)...")
            
            # 2. Парсинг деталей параллельно
            completed = 0
            with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                future_to_url = {executor.submit(self.parse_organization_page_worker, url): url for url in final_links}
                
                for future in concurrent.futures.as_completed(future_to_url):
                    if self.task_id not in tasks or tasks[self.task_id]['status'] == 'stopped':
                        executor.shutdown(wait=False)
                        break
                        
                    data = future.result()
                    if data:
                        tasks[self.task_id]['results'].append({
                            "id": completed + 1,
                            **data
                        })
                    
                    completed += 1
                    if completed % 5 == 0:
                        log_message(self.task_id, f"📦 Готово {completed}/{len(final_links)}")

            log_message(self.task_id, "✅ Сбор данных завершен!")
            tasks[self.task_id]['status'] = 'completed'
            
        except Exception as e:
            log_message(self.task_id, f"❌ Критическая ошибка: {e}")
            tasks[self.task_id]['status'] = 'error'
        finally:
            if self.driver:
                self.driver.quit()

@app.route('/')
def index():
    return render_template('index_v3.html')

@app.route('/parse', methods=['POST'])
def parse():
    data = request.json
    task_id = str(uuid.uuid4())
    tasks[task_id] = {
        'status': 'running',
        'logs': [],
        'results': [],
        'requested': int(data.get('many', 10))
    }
    parser = YandexMapsParserMultiQuery(task_id, data.get('city'), data.get('org_type'), int(data.get('many', 10)))
    threading.Thread(target=parser.run).start()
    return jsonify({'task_id': task_id})

@app.route('/status/<task_id>')
def get_status(task_id):
    if task_id not in tasks:
        return jsonify({'error': 'Task not found'}), 404
    return jsonify(tasks[task_id])

@app.route('/download/<task_id>')
def download_excel(task_id):
    if task_id not in tasks or not tasks[task_id]['results']:
        return "No data available", 404
    
    df = pd.DataFrame(tasks[task_id]['results'])
    column_mapping = {
        'id': '№',
        'name': 'Название',
        'address': 'Адрес',
        'phone': 'Телефон',
        'site': 'Сайт',
        'rating': 'Рейтинг',
        'url': 'Ссылка на карты'
    }
    # Ensure all columns exist
    for col in column_mapping.keys():
        if col not in df.columns:
            df[col] = 'N/A'
            
    df = df.rename(columns=column_mapping)
    
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Организации')
    
    output.seek(0)
    filename = f"yandex_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    
    return send_file(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=filename
    )

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)

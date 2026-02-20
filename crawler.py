from urllib.parse import quote
import asyncio
from curl_cffi.requests import AsyncSession 
from selectolax.lexbor import LexborHTMLParser
import logging
from datetime import datetime
import json, random


logging.basicConfig(
    filename=f"parser_log_{datetime.now().strftime('%Y-%m.%d_%H-%M-%S')}.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | [%(funcName)s] | %(message)s",
    encoding="utf-8",
    datefmt="%Y-%m-%d %H:%M:%S"
)

logger = logging.getLogger(__name__)


BASE_URL = "https://jobs.dou.ua/"
async def get_all_categories(session: AsyncSession):
    categories = {}
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
        "Accept-Language": "uk-UA,uk;q=0.9,en-US;q=0.8,en;q=0.7",
        "Sec-Ch-Ua": '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
        "Sec-Ch-Ua-Mobile": "?0",
        "Sec-Ch-Ua-Platform": '"Windows"',
    }
    try:
        response = await session.get(BASE_URL, headers=headers, impersonate="chrome120")
        if response.status_code != 200:
            logging.error(f"БЛОКИРОВКА! URL: {response.url}")
            logging.error(f"Статус-код: {response.status_code}")
            reason = getattr(response, 'reason', 'No reason info')
            logging.error(f"Описание статуса: {reason}")
            logging.error(f"Ответ: {response.text[:300]}")
        parser = LexborHTMLParser(response.text)
        cat_links = parser.css("a.cat-link")
        for cat in cat_links:
            link = cat.attributes.get("href")
            name = cat.text(strip=True)
            categories[name] = link
        return categories
    except Exception as e:
        logging.error(f"Ошибка при парсинге: {e}")
    

async def fetch_vacancies(session: AsyncSession, url: str, count: int, name_category: str):
    encoded_category = quote(name_category)
    url = f"https://jobs.dou.ua/vacancies/xhr-load/?category={encoded_category}"
    csrf_token = session.cookies.get("csrftoken", "")
    headers = {"X-CSRFToken": csrf_token,
    "X-Requested-With": "XMLHttpRequest",
    "Referer": url,
    "Origin": "https://jobs.dou.ua",  # Обязательно для POST запросов
    "Accept": "application/json, text/javascript, */*; q=0.01",
}
    form_data = {"csrfmiddlewaretoken": csrf_token, "count": count}
    try:
        response = await session.post(url, data=form_data, headers=headers, impersonate="chrome120", timeout=10.0)
        if response.status_code != 200:
            logging.error(f"БЛОКИРОВКА! URL: {response.url}")
            logging.error(f"Статус-код: {response.status_code}")
            reason = getattr(response, 'reason', 'No reason info')
            logging.error(f"Описание статуса: {reason}")
            logging.error(f"Ответ: {response.text[:300]}") 
        if response.status_code == 200:
            data = response.json()
            html_content = data.get("html", "")
            if not html_content or len(html_content) < 50:
                return []
            parser = LexborHTMLParser(html_content)
            links = []
            for node in parser.css("a.vt"):
                href = node.attributes.get("href")
                if href:
                    links.append(href) 
            return links
        else:
            logging.error(f"Ошибка {response.status_code} на count {count}")
    except Exception as e:
        logging.error(f"Ошибка при парсинге: {e}")


async def main():

    all_links = {} 
    tasks = []
    async def check_ip(session):
        resp = await session.get("https://api.ipify.org?format=json")
        logging.info(f"Скрипт работает с IP: {resp.json()['ip']}")
    async with AsyncSession() as session:
        await check_ip(session)
        # Получаем список всех категорий с главной страницы
        categories = await get_all_categories(session)
        if not categories:
            logging.error("Не удалось получить категории.")
            return

        for name_category, url_category in categories.items():
        
            if name_category == "QA": 
                break

            # Создаем отдельную задачу для каждой категории
            async def run_category(name=name_category, url=url_category):
                await asyncio.sleep(random.uniform(1, 15))
                logging.info(f"Сбор категории: {name}")
                
                # Заходим на страницу категории, чтобы получить CSRF токен
                await asyncio.sleep(random.uniform(3, 4))
                await session.get(url, impersonate="chrome120")
                
                current_count = 0
                total_for_cat = 0
                
                while True:
                    # Загружаем порцию вакансий
                    links = await fetch_vacancies(session, url, current_count, name)
                    
                    if not links:
                        logging.info(f"--- Категория {name} полностью собрана. ---")
                        break
                    
                    # setdefault Берет (или создает) список для этой категории в словаре all_links
                    #  Добавляет туда новые ссылки из списка links.
                    all_links.setdefault(name, []).extend(links)
                    
                    batch_size = len(links)
                    total_for_cat += batch_size
                    logging.info(f"[{name}] +{batch_size} шт. (Всего в категории: {total_for_cat})")
                    
                    # Смещение увеличиваем на реально полученное число
                    current_count += batch_size
            tasks.append(asyncio.create_task(run_category()))
        await asyncio.gather(*tasks)

    with open("all_links.json", "w", encoding="utf-8") as f:
        json.dump(all_links, f, ensure_ascii=False, indent=4)
        
    logging.info(f"Сбор завершен. Всего категорий: {len(all_links)}")


if __name__ == "__main__":
    
    asyncio.run(main())
import asyncio, json
from concurrent.futures import ProcessPoolExecutor
from curl_cffi.requests import AsyncSession
from selectolax.lexbor import LexborHTMLParser
import math, time, random


async def vacancy_details(session, category, url):
    await asyncio.sleep(random.uniform(1, 3))
    response = await session.get(url, impersonate="chrome120")
    parser = LexborHTMLParser(response.text)
    title_html = parser.css_first("h1.g-h2")
    title = title_html.text(strip=True) if title_html else "Заголовок не найден"
    location_html = parser.css_first("span.place")
    location = location_html.text(strip=True) if location_html else "Локация не найдена"
    description_html = parser.css_first("div.b-typo.vacancy-section")
    description = description_html.text(strip=True) if description_html else "Описание не найдено"
    return {
            "category": category,
            "title": title,
            "location": location,
            "description": description,
            "url": url
            }


def process_workers(url_chunk):
    async def run_chunk():
        async with AsyncSession() as session:
            tasks = [vacancy_details(session, cat, url) for cat, url in url_chunk]
            return await asyncio.gather(*tasks)
    return asyncio.run(run_chunk())



def main():
    input_files = "all_links.json"
    try:
        with open(input_files, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e: 
        print(f"Ошибка: {e}")
    all_tasks = []
    for category_name, urls in data.items():
        for url in urls:
            all_tasks.append((category_name, url))
    cpu_cores = 4
    chunk_size = math.ceil(len(all_tasks)/cpu_cores)
    chunks = [all_tasks[i:i+chunk_size] for i in range(0, len(all_tasks), chunk_size)]# for i in range(з якого почати?,до якого числа ітерувати?,з яким кроком?(на скільки має змінюватись і))
    print(all_tasks[0])
    # for i in range(0, len(all_tasks), chunk_size):
    #     print(i)
    #     print(i+chunk_size)
    print(f"Запускаем: {cpu_cores} ядра, для {len(all_tasks)} вакансий.")
    total_results = []
    with ProcessPoolExecutor(max_workers=cpu_cores) as executor:
        results = list(executor.map(process_workers, chunks))
        for b in results:
            total_results.extend([item for item in b if item])
    with open("all_vacancies.json", "w", encoding="utf-8") as f:
        json.dump(total_results, f, ensure_ascii=False, indent=4)


if __name__ == "__main__":
    start = time.time()
    main()
    finish = time.time()
    print(f"Время выполнения: {finish-start}")
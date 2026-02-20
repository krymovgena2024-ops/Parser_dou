import asyncio, json, asyncpg, os
from dotenv import load_dotenv


load_dotenv()
db_url = os.getenv("db_url")


async def save_to_db(data):
    conn = await asyncpg.connect(db_url)
    query = """
        INSERT INTO vacancies (category, vacancy_name, vacancy_description, location, url)
        VALUES ($1, $2, $3, $4, $5)
"""
    values = [
        (item["category"],item["title"], item["description"], item["location"], item["url"]) for item in data]
    await conn.executemany(query, values)
    await conn.close()
    print("Данные сохранены")


async def main():
    try:
        with open("all_vacancies.json", "r", encoding="utf-8") as f:
                data = json.load(f)
                if data:
                    await save_to_db(data) 
                else:
                    print("Json пустой")
    except Exception as e:
        print(f"Ошибка: {e}")


if __name__ == "__main__":
    asyncio.run(main())
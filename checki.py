# import os
import re
import joblib
import re
import logging
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from datetime import datetime
from functools import lru_cache

model_artifacts = joblib.load('optimized_classifier.joblib')
model = model_artifacts['model']
preprocessor = model_artifacts['preprocessor']

categories = [
    "Сладости",
    "Снеки",
    "Мясо и Птица",
    "Рыба",
    "Овощи и Фрукты",
    "Молочные продукты",
    "Гарниры",
    "Хлебные изделия",
    "Прочее"
]

@lru_cache(maxsize=100)
def categorize_item_ml(name):
    try:
        # Предобработка
        processed_text = preprocessor.process(name)
        prediction = model.predict([processed_text])[0]
        return prediction
        
    except Exception as e:
        logging.error(f"Ошибка классификации: {str(e)}")
        return "Прочее"

def parse_receipt_via_qr(qr_image_path):
    try:
        options = webdriver.ChromeOptions()
        options.add_argument("--headless")
        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")
        driver = webdriver.Chrome(options=options)
        
        driver.get("https://proverkacheka.com/?hl=ru_RU")
        
        # Загрузка QR-кода
        upload = WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='file']"))
        )
        upload.send_keys(qr_image_path)
        
        # Ожидание загрузки данных чека
        WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.CLASS_NAME, "b-check_item"))
        )
        
        date_blocks = driver.find_elements(By.CLASS_NAME, "b-check_vblock-middle")
        receipt_date = None
        
        # выражение для поиска даты в формате ДД.ММ.ГГГГ ЧЧ:ММ
        date_pattern = re.compile(r'\b(\d{2}\.\d{2}\.\d{4})\s\d{2}:\d{2}\b')
        
        for block in date_blocks:
            text = block.text.strip()
            match = date_pattern.search(text)
            if match:
                date_str = match.group(1)  # Извлекаем только дату без времени
                try:
                    # ISO формат (YYYY-MM-DD)
                    dt = datetime.strptime(date_str, "%d.%m.%Y")
                    receipt_date = dt.strftime("%Y-%m-%d")
                    break
                except ValueError:
                    continue
        
        # Если дата не найдена
        if not receipt_date:
            receipt_date = datetime.now().strftime("%Y-%m-%d")
            print("⚠️ Дата чека не распознана, используется текущая дата")
        
        # Парсинг товаров с передачей даты
        items = driver.find_elements(By.CLASS_NAME, "b-check_item")
        parsed_items = [parse_item(item.text, receipt_date) for item in items]
        
        # Определение категорий
        for item in parsed_items:
            item["category"] = categorize_item_ml(item["name"])
        
        return parsed_items
    
    except Exception as e:
        logging.error(f"🚨 Критическая ошибка: {str(e)}")
        return None
    
    finally:
        if 'driver' in locals():
            driver.quit()

def parse_item(raw_text, receipt_date):
    pattern = r"""
        ^\d+\s+          # Номер позиции
        (.+?)\s+         # Название товара
        (\d+[.,]?\d*)\s+ # Цена
        (\d+[.,]?\d*)\s+ # Количество
        (\d+[.,]?\d*)$   # Сумма
    """
    
    # Нормализация текста
    text = re.sub(r'\s+', ' ', raw_text.strip())
    text = text.replace(',', '.')
    
    match = re.search(pattern, text, re.VERBOSE)
    
    if match:
        try:
            return {
                "name": re.sub(r'\s*\d+[.,]?\d*\s*[гкгмл%шт]*', '', match.group(1).strip()),
                "price": float(match.group(2)),
                "quantity": float(match.group(3)),
                "total": float(match.group(4)),
                "category": "Прочее",
                "date": receipt_date
            }
        except ValueError:
            return default_values(text, receipt_date)
    else:
        return default_values(text, receipt_date)

def default_values(raw_text, receipt_date):
    numbers = re.findall(r'\d+[.,]?\d*', raw_text)
    try:
        price = float(numbers[-2]) if len(numbers) >= 2 else 0.0
        quantity = float(numbers[-1]) if len(numbers) >= 1 else 1.0
        total = price * quantity
    except:
        price = 0.0
        quantity = 1.0
        total = 0.0
    
    return {
        "name": re.sub(r'\d+[.,]?\d*', '', raw_text).strip(),
        "price": price,
        "quantity": quantity,
        "total": total,
        "category": "Прочее",
        "date": receipt_date
    }

if __name__ == "__main__":
    result = parse_receipt_via_qr("/Users/martinabaltykova/cheks_budget/check1.jpg")
    if result:
        for item in result:
            logging.info(f"{item['name'][:30]:<30} | {item['category']}")
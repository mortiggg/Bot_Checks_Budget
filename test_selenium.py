import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

def parse_receipt_via_qr(qr_image_path):
    try:
        # Настройка хрома
        options = webdriver.ChromeOptions()
        options.add_argument("--start-maximized")
        driver = webdriver.Chrome(options=options)
        
        driver.get("https://proverkacheka.com/?hl=ru_RU")
        
        # Загружаем QR-код
        upload = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='file']"))
        )
        upload.send_keys(qr_image_path)
        
        time.sleep(10)  # Увеличим время ожидания
        
        # Извлекаем данные
        items = driver.find_elements(By.CLASS_NAME, "item-name")
        prices = driver.find_elements(By.CLASS_NAME, "item-price")
        
        receipt_data = []
        for item, price in zip(items, prices):
            receipt_data.append({
                "name": item.text,
                "price": float(price.text.replace("₽", "").strip())  # Конвертируем в число
            })
        
        return receipt_data
    
    except Exception as e:
        print(f"Ошибка: {e}")
        return None
    
    finally:
        driver.quit()  # Закрываем браузер в любом случае
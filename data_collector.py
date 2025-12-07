import time
import random
import json
import re
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains

BASE_URL = "https://5ka.ru"
CATEGORIES = {
    "Молочные продукты":"/catalog/molochnaya-produktsiya-i-yaytso--251C12887/",
    "Сладости":"/catalog/sladosti--251C12900/",
    "Снеки":"/catalog/sneki-i-chipsy--251C12901/",
    "Мясо и Птица":"/catalog/myaso-ptitsa-kolbasy--251C12889/",
    "Рыба":"/catalog/ryba-i-moreprodukty--251C12890/",
    "Овощи и Фрукты":"/catalog/ovoshchi-frukty-orekhi--251C12886/",
    "Гарниры":"/catalog/bakaleya--251C12902/",
    "Хлебные изделия":"/catalog/khleb-i-vypechka--251C12888/"
}

def human_like_delay(min=0.5, max=2.0):
    time.sleep(random.uniform(min, max))

def setup_driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--start-maximized")
    options.add_argument("--disable-infobars")
    options.add_argument("--disable-notifications")
    options.add_argument("user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/104.0.5112.79 Safari/537.36")
    
    driver = webdriver.Chrome(options=options)
    driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
        "source": """
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            })
        """
    })
    return driver

def accept_cookies(driver):
    try:
        cookie_btn = WebDriverWait(driver, 15).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, "button[class*='cookie-notification__apply']"))
        )
        ActionChains(driver).move_to_element(cookie_btn).click().perform()
        print("✓ Куки приняты")
        human_like_delay()
    except Exception as e:
        print("⚠ Не удалось принять куки:", str(e))

def scroll_page(driver):
    last_height = driver.execute_script("return document.body.scrollHeight")
    scroll_attempts = 0
    
    while scroll_attempts < 5:
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        human_like_delay(1.5, 2.5)
        
        new_height = driver.execute_script("return document.body.scrollHeight")
        if new_height == last_height:
            scroll_attempts += 1
        else:
            scroll_attempts = 0
        last_height = new_height

def parse_category(driver, category_url):
    try:
        driver.get(BASE_URL + category_url)
        print("⌛ Загружаем категорию...")
        
        # Ожидание основного контента
        WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "div[class*='chakra-stack'][class*='t6ajov2c-']"))
        )
        
        accept_cookies(driver)
        scroll_page(driver)
        
        # Сбор товаров
        products = []
        items = driver.find_elements(By.CSS_SELECTOR, "div[class*='O94ePDzP-']")
        print(f"🔍 Найдено {len(items)} элементов")
        
        for item in items:
            try:
                name = item.find_element(By.CSS_SELECTOR, "p[class*='chakra-text'][class*='SdLEFc2B-']").text
                clean_name = re.sub(r'\d+[,.]?\d*\s*[гкгмл%шт]+', '', name, flags=re.IGNORECASE).strip()
                products.append(clean_name.lower())
            except Exception as e:
                print(f"⚠ Ошибка парсинга: {str(e)}")
        
        return products
        
    except Exception as e:
        print(f"🔥 Критическая ошибка: {str(e)}")
        return []

def main():
    driver = setup_driver()
    dataset = {}
    
    try:
        for category_name, category_path in CATEGORIES.items():
            print(f"\n🏁 Начинаем парсинг категории: {category_name}")
            start_time = time.time()
            
            products = parse_category(driver, category_path)
            dataset[category_name] = products
            
            print(f"✅ Успешно собрано: {len(products)} товаров")
            print(f"⏱ Затраченное время: {round(time.time()-start_time, 1)} сек.")
            human_like_delay(2, 4)
            
    finally:
        driver.quit()
    
    with open("5ka_dataset.json", "w", encoding="utf-8") as f:
        json.dump(dataset, f, ensure_ascii=False, indent=2)
    
    total = sum(len(v) for v in dataset.values())
    print(f"\n🎉 Всего собрано товаров: {total}")

if __name__ == "__main__":
    main()
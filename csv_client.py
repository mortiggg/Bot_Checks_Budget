import csv
import os
import logging
from datetime import datetime
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class CSVClient:
    def __init__(self, csv_file_path):
        self.csv_file_path = csv_file_path
        self.fieldnames = ['Date', 'Name', 'Price', 'Quantity', 'Total', 'Category', 'UserID']
        
        if not os.path.exists(self.csv_file_path):
            with open(self.csv_file_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, delimiter=';', fieldnames=self.fieldnames)
                writer.writeheader()

    def add_record(self, item, user_id):
        try:
            with open(self.csv_file_path, 'a', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, delimiter=';', fieldnames=self.fieldnames)
                
                # Преобразуем числа в правильный формат
                price = float(item['price'])#.replace('₽', '').replace(',', '.').strip())
                quantity = float(item['quantity'])#.replace(',', '.'))
                total = float(item['total'])#.replace('₽', '').replace(',', '.').strip())
                
                writer.writerow({
                    'Date': item['date'],
                    'Name': item['name'].replace(',', ';'),
                    'Price': price,
                    'Quantity': quantity,
                    'Total': total,
                    'Category': item['category'],
                    'UserID': str(user_id)
                })
            return True
        except Exception as e:
            logger.error(f"Ошибка сохранения: {str(e)}")
            return False

    async def get_records(self, user_id, year, month=None):
        records = []
        year = int(year)
        if month is not None:
            month = int(month)
        
        try:
            with open(self.csv_file_path, 'r', newline='', encoding='utf-8') as f:
                reader = csv.DictReader(f, delimiter=';')
                for row in reader:
                    # Проверяем соответствие user_id
                    if row['UserID'] != str(user_id):
                        logging.debug(f"Skip row due to userId filter")
                        continue
                    
                    # Парсим дату
                    try:
                        record_date = datetime.strptime(row['Date'], '%Y-%m-%d')
                    except ValueError:
                        logging.warning(f"Invalid date format: {row['Date']}")
                        continue
                    
                    # Фильтруем по году и месяцу
                    if record_date.year != year:
                        logging.debug(f"Skip row due to year filter")
                        continue
                    if month and record_date.month != month:
                        logging.debug(f"Skip row due to month filter")
                        continue
                    
                    records.append({
                        'date': row['Date'],
                        'total': float(row['Total']),#.replace(',', '.')),
                        # 'total': row['Total'],#.replace(',', '.')),
                        'category': row['Category']
                    })
            logging.info(f"Results = {records}")
            return records
        except Exception as e:
            logger.error(f"Ошибка чтения: {row}; {e}")
            return []

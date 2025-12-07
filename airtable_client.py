import json
import requests
import aiohttp
import logging

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class AirtableClient:
    def __init__(self, config):
        self.api_key = config['AIRTABLE_API_KEY']
        self.base_id = config['AIRTABLE_BASE_ID']
        self.table_name_id = config['AIRTABLE_TABLE_ID']
        self.url = f"https://api.airtable.com/v0/{self.base_id}/{self.table_name_id}"
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

    def add_record(self, item, user_id):
        try:
            data = {
                "records": [{
                    "fields": {
                        "Name": item['name'],
                        "Price": float(item['price']),
                        "Quantity": float(item['quantity']),
                        "Total": float(item['total']),
                        "Category": item['category'],
                        "Date": item['date'],
                        "UserID": str(user_id)
                    }
                }]
            }

            response = requests.post(
                self.url, 
                headers=self.headers, 
                json=data
            )
            
            logger.debug(f"Тело запроса: {json.dumps(data, indent=2)}")
            
            response.raise_for_status()
            return True
            
        except Exception as e:
            logger.error(f"Ошибка сохранения: {str(e)}")
            return False

    async def get_records(self, user_id, year, month=None):
        """Получение данных за год или конкретный месяц"""
        try:
            if month:
                # Фильтр для конкретного месяца
                formula = (
                    f"AND(YEAR({{Date}}) = {year}, "
                    f"MONTH({{Date}}) = {int(month)}, "
                    f"{{UserID}} = '{user_id}')"
                )
            else:
                # Фильтр для всего года
                formula = (
                    f"AND(YEAR({{Date}}) = {year}, "
                    f"{{UserID}} = '{user_id}')"
                )

            params = {
                "filterByFormula": formula,
                "pageSize": 100,
            }
            all_records = []
            async with aiohttp.ClientSession() as session:
                while True:
                    async with session.get(self.url, headers=self.headers, params=params) as resp:
                        resp.raise_for_status()
                        data = await resp.json()
                        all_records.extend(data.get('records', []))
                        offset = data.get('offset')
                        if not offset:
                            break
                        params['offset'] = offset
            return [
                {
                    'date': rec['fields'].get('Date'),
                    'total': rec['fields'].get('Total', 0),
                    'category': rec['fields'].get('Category', 'Прочее')
                }
                for rec in all_records
            ]

                
        except Exception as e:
            logger.error(f"Ошибка: {str(e)}")
            return []
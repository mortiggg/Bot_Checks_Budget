import json
import logging
import tempfile
import nest_asyncio
import pandas as pd
import matplotlib
import matplotlib.pyplot as plt
# import numpy as np
# import seaborn as sns
# import asyncio
from itertools import batched
from preprocessor import AdvancedPreprocessor
from csv_client import CSVClient
from checki import parse_receipt_via_qr
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, CallbackContext
from io import BytesIO
from telegram import InputMediaPhoto
# from datetime import datetime
# from airtable_client import AirtableClient
# from concurrent.futures import ThreadPoolExecutor

matplotlib.use('Agg')

nest_asyncio.apply()
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class ReceiptBot:
    def __init__(self, config):
        self.application = Application.builder().token(config['TELEGRAM_TOKEN']).build()
        # self.airtable = AirtableClient(config)
        self.airtable = CSVClient('Бюджет_таблица.csv')
        self._setup_handlers()

    def _setup_handlers(self):
        self.application.add_handler(CommandHandler("start", self._start))
        self.application.add_handler(MessageHandler(filters.PHOTO, self._handle_photo))
        self.application.add_handler(CommandHandler("stats", self._show_stats))
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self._handle_stats_input))

    async def _start(self, update: Update, context: CallbackContext):
        await update.message.reply_text(
            "📊 Привет! Я бот для учета расходов.\n"
            "Просто отправь мне фото чека, и я сохраню данные.\n"
            "Команды:\n"
            "/stats - статистика расходов"
        )

    async def _handle_photo(self, update: Update, context: CallbackContext):
        user = update.message.from_user
        try:
            photo_file = await update.message.photo[-1].get_file()
            
            with tempfile.NamedTemporaryFile(suffix='.jpg') as tmp:
                await photo_file.download_to_drive(tmp.name)
                
                # Парсинг чека
                parsed_items = parse_receipt_via_qr(tmp.name)
                
                if not parsed_items:
                    await update.message.reply_text("❌ Не удалось распознать чек")
                    return
                
                # Сохранение в Airtable
                success_count = 0
                for item in parsed_items:
                    if self.airtable.add_record(item, user.id):
                        success_count += 1

                # # Сохранение в CSV-файл
                # success_count = 0
                # for item in parsed_items:
                #     if await asyncio.to_thread(self.airtable.add_record, item, user.id):
                #         success_count += 1


                
                # Отчет
                await update.message.reply_text(
                    f"✅ Успешно сохранено: {success_count}/{len(parsed_items)} позиций\n"
                    f"📈 Посмотреть статистику: /stats"
                )
                
        except Exception as e:
            await update.message.reply_text(f"🚨 Ошибка: {str(e)}")

    async def _show_stats(self, update: Update, context: CallbackContext):
        await update.message.reply_text(
            "Введите год (например: 2025) или месяц и год (например: 04 2025)"
        )
        context.user_data['awaiting_stats'] = True

    async def _handle_stats_input(self, update: Update, context: CallbackContext):
        if not context.user_data.get('awaiting_stats'):
            return

        try:
            input_text = update.message.text.strip()
            
            if ' ' in input_text:
                month, year = input_text.split()
                stats_type = 'month'
            else:
                year = input_text
                stats_type = 'year'
                month = None
            
            user_id = update.message.from_user.id
            
            # Получаем данные
            records = await self.airtable.get_records(user_id, year, month)
            
            if not records:
                await update.message.reply_text("📭 Нет данных за указанный период")
                return
                
            # Обработка данных
            df = pd.DataFrame(records)
            df['date'] = pd.to_datetime(df['date'], errors='coerce')
            df['month'] = df['date'].dt.month
            df = df.dropna(subset=['date'])
            print("Всего записей:", len(df))
            print("Неудачных дат:", df['date'].isna().sum())

            # await update.message.reply_text(
            #     "Первые строки данных:\n" +
            #     df[['date','category','total']].head(8).to_string(index=False)
            # )
            
            # Генерация графиков
            if stats_type == 'year':
                images = self._generate_month_charts(df, month, year)
                report = f"📊 Статистика за {year} год"
            else:
                images = self._generate_month_charts(df, month, year)
                report = f"📊 Статистика за {month}.{year}"
                
            # Отправка результатов
            await update.message.reply_text(report)
            # Workaround: максимальный размер альбома в телеграмме равен 10
            for batch in batched(images, 10):
                media_group = [InputMediaPhoto(img) for img in batch]
                await update.message.reply_media_group(media=media_group)

        except Exception as e:
            await update.message.reply_text(f"🚨 Ошибка: {str(e)}")
        finally:
            context.user_data['awaiting_stats'] = False

        def _process_data(self, records, month, year):
            """Синхронная обработка данных для выполнения в потоке"""
            # Создаем DataFrame с обработкой ошибок
            df = pd.DataFrame(records)
            df['date'] = pd.to_datetime(df['date'], errors='coerce')
            df = df.dropna(subset=['date'])
            df['month'] = df['date'].dt.month
            
            # Генерируем отчет
            report = self._generate_text_report(df, month, year)
            
            # Генерируем графики
            images = self._generate_charts(df, month, year)
            
            return report, images

        def _generate_text_report(self, df, month, year):
            # Сводка по категориям
            monthly_stats = df.groupby('category')['total'].sum().reset_index()
            report = f"📊 Статистика за {month}.{year}\n\n"
            
            for _, row in monthly_stats.iterrows():
                report += f"{row['category']}: {row['total']:.2f} ₽\n"
            
            return report

    def _generate_month_charts(self, df, month, year):
        """Графики за конкретный месяц"""
        images = []
        
        # График по категориям
        category_data = df.groupby(['month', 'category'])['total'].sum().sort_values(ascending=False)
        for month in range(1, 13):
            plt.style.use('ggplot')
            plt.rcParams.update({'font.family': 'DejaVu Sans'})
            fig, ax = plt.subplots(figsize=(12,7), dpi=150)
            
            month_data = category_data.reset_index()
            month_data = month_data[month_data['month'] == month]
            colors = plt.cm.tab20c(range(len(month_data)))
            bars = ax.bar(month_data['category'], month_data['total'], color=colors, edgecolor='black')
            
            ax.set_title(f'Распределение трат по категориям ({month}.{year})\n', 
                        fontsize=14, fontweight='bold')
            ax.set_ylabel('Сумма, ₽', fontsize=12)
            ax.tick_params(axis='x', rotation=45)
            ax.grid(axis='y', linestyle='--', alpha=0.7)
            
            # Подписи значений
            for bar in bars:
                ax.text(bar.get_x() + bar.get_width()/2, 
                        bar.get_height() + 0.02*bar.get_height(),
                        f'{bar.get_height():.2f}',
                        ha='center', 
                        va='bottom',
                        fontsize=9)
            
            buf = BytesIO()
            fig.savefig(buf, format='png', bbox_inches='tight')
            buf.seek(0)
            images.append(buf)
            plt.close(fig)
        return images

    
    def _generate_year_charts(self, df, year):
        """Графики за весь год"""
        plt.style.use('ggplot')
        plt.rcParams.update({'font.family': 'DejaVu Sans'})

        images = []
        
        # График по месяцам (все 12 месяцев)
        fig, ax = plt.subplots(figsize=(14, 7), dpi=150)
        
        # Создаем ряд за весь год
        all_months = pd.DataFrame({'month': range(1,13)})
        monthly_data = df.groupby(df['date'].dt.month)['total'].sum().reset_index()
        merged_data = pd.merge(all_months, monthly_data, 
                            left_on='month', 
                            right_on='date', 
                            how='left').fillna(0)


        # Создаем градиент из 12 цветов
        cmap = plt.cm.get_cmap('viridis', 12)  # 'viridis' можно заменить на другую карту
        colors = [cmap(i) for i in range(12)]  # Генерируем 12 цветов

        # Рисуем столбцы с градиентом
        bars = ax.bar(merged_data['month'], 
              merged_data['total'], 
              color=colors, 
              edgecolor='black')
        
        ax.set_title(f'Распределение трат по месяцам ({year})\n', fontsize=14, fontweight='bold')
        ax.set_xticks(range(1,13))
        ax.set_xticklabels([f'{m:02d}' for m in range(1,13)])
        ax.set_xlabel('Месяц', fontsize=12)
        ax.set_ylabel('Сумма, ₽', fontsize=12)
        ax.grid(axis='y', linestyle='--', alpha=0.7)
        
        # Добавляем подписи
        for bar in bars:
            height = bar.get_height()
            if height > 0:
                ax.text(bar.get_x() + bar.get_width()/2, 
                        height + 0.05*height,
                        f'{height:.2f}',
                        ha='center', 
                        va='bottom',
                        fontsize=9)
        
        buf = BytesIO()
        fig.savefig(buf, format='png', bbox_inches='tight')
        buf.seek(0)
        images.append(buf)
        plt.close(fig)
    
        return images


    def run(self):
        self.application.run_polling()

if __name__ == "__main__":
    # Загрузка конфига
    with open('config.json', 'r') as f:
        config = json.load(f)
    
    # Проверка токена
    if not config.get('TELEGRAM_TOKEN'):
        raise ValueError("Telegram token not found in config.json!")
    
    bot = ReceiptBot(config)
    bot.run()
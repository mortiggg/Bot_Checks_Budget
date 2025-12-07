FROM selenium/standalone-chromium:137.0-chromedriver-137.0

USER root

WORKDIR /ckecks_budget
COPY . .

RUN pip install --no-cache-dir --upgrade -r requirements.txt

ENV PYTHONPATH=..
CMD [ "python3", "bot.py" ]

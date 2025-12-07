import re
import pandas as pd
from nltk.stem.snowball import RussianStemmer

class AdvancedPreprocessor:
    def __init__(self):
        self.stemmer = RussianStemmer()
        self.stop_words = set(pd.read_csv('russian_stopwords.txt', header=None)[0].tolist())
        self.regex = re.compile(r'[^а-яё\s]')
        self.keywords = {
            'овощи': {'овощ', 'фрукт', 'помидор', 'огурц', 'яблок'},
            'гарниры': {'крупа', 'макарон', 'рис', 'гречк', 'перловк'},
            'снеки': {'чипс', 'снек', 'солен', 'арахис', 'миндал', 'грецк', 'кешью', 'сухар'}
        }
        
    def process(self, text):
        text = text.lower()
        text = self.regex.sub(' ', text)
        tokens = [
            self.stemmer.stem(word) 
            for word in text.split() 
            if word not in self.stop_words and len(word) > 2
        ]
        for category, words in self.keywords.items():
            if any(w in tokens for w in words):
                tokens.append(f'kw_{category}')
        return ' '.join(tokens)
import json
import joblib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from preprocessor import AdvancedPreprocessor
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, VotingClassifier
from sklearn.svm import SVC
from sklearn.model_selection import train_test_split, GridSearchCV, cross_val_score
from sklearn.metrics import classification_report, confusion_matrix, ConfusionMatrixDisplay
from sklearn.pipeline import Pipeline
from imblearn.over_sampling import SMOTE

# АД
def analyze_data(data):
    df = pd.DataFrame(data, columns=["text", "category"])
    
    print("\nРаспределение категорий:")
    print(df["category"].value_counts())
    
    # Визуализация
    plt.figure(figsize=(10,6))
    df["category"].value_counts().plot(kind='bar')
    plt.title("Распределение категорий")
    plt.xticks(rotation=45)
    plt.show()

    df['length'] = df['text'].apply(len)
    df['length'].hist(bins=30)
    plt.title("Распределение длины названий")
    plt.show()

# пайплайн
from imblearn.pipeline import Pipeline

def create_pipeline():
    tfidf = TfidfVectorizer(
        ngram_range=(1, 2),
        min_df=3,
        max_df=0.85,
        sublinear_tf=True
    )
    
    models = [
        ('lr', LogisticRegression(
            solver='saga',
            multi_class='multinomial',
            max_iter=1000,
            class_weight='balanced'
        )),
        ('svm', SVC(
            probability=True,
            class_weight='balanced'
        )),
        ('rf', RandomForestClassifier(
            class_weight='balanced'
        ))
    ]
    
    return Pipeline([
        ('tfidf', tfidf),
        ('smote', SMOTE(sampling_strategy='not majority')),
        ('ensemble', VotingClassifier(
            estimators=models,
            voting='soft',
            weights=[2, 1, 1]
        ))
    ])

# 4. Кросс-валидация и оптимизация
def optimize_model(X, y):
    pipeline = create_pipeline()
    
    # сетка параметров
    params = {
        'tfidf__ngram_range': [(1, 2)],
        'tfidf__max_df': [0.85],
        'ensemble__lr__C': [1.0],
        'ensemble__svm__C': [0.5]
    }
    
    grid = GridSearchCV(
        pipeline,
        params,
        cv=2,
        scoring='f1_weighted',
        n_jobs=-1,
        verbose=1,
        error_score='raise'  # Для детализации ошибок
    )
    
    grid.fit(X, y)
    
    return grid.best_estimator_

# Визуализация результатов
def plot_results(model, X_test, y_test):
    # Матрица ошибок
    y_pred = model.predict(X_test)
    cm = confusion_matrix(y_test, y_pred, normalize='true')
    
    disp = ConfusionMatrixDisplay(
        confusion_matrix=cm,
        display_labels=model.classes_
    )
    
    fig, ax = plt.subplots(figsize=(12,10))
    disp.plot(ax=ax, xticks_rotation=90)
    plt.title("Нормализованная матрица ошибок")
    plt.show()

# 
if __name__ == "__main__":
    with open('5ka_dataset.json', 'r', encoding='utf-8') as f:
        dataset = json.load(f)
    
    data = []
    for category, products in dataset.items():
        data.extend([(product, category) for product in products if len(product) > 3])

    # АД
    analyze_data(data)
    
    # Предобработка
    preprocessor = AdvancedPreprocessor()
    X = [preprocessor.process(item[0]) for item in data]
    y = [item[1] for item in data]
    
    # Разделение данных
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, 
        test_size=0.2, 
        stratify=y,
        random_state=42
    )
    
    # Оптимизация модели
    model = optimize_model(X_train, y_train)
    
    # Оценка
    y_pred = model.predict(X_test)
    print("\nОтчет классификации:")
    print(classification_report(y_test, y_pred))
    
    # Визуализация
    plot_results(model, X_test, y_test)
    
    # Сохранение модели
    joblib.dump({
        'model': model,
        'preprocessor': preprocessor
    }, 'optimized_classifier.joblib')
    
    # Кросс-валидация
    scores = cross_val_score(model, X, y, cv=3, scoring='f1_weighted')
    print(f"\nСредний F1-score на кросс-валидации: {np.mean(scores):.3f}")
    
    # Тестовые примеры
    test_samples = [
        "молоко пастеризованное 3.2%",
        "чипсы картофельные со вкусом сыра",
        "рис басмати рассыпчатый",
        "яблоки красные сладкие"
    ]
    
    preprocessed = [preprocessor.process(t) for t in test_samples]
    predictions = model.predict(preprocessed)
    predictions = [str(pred) for pred in predictions]  # Конвертация numpy.str_ в str
    
    
    print("\nТестовые предсказания:")
    for text, pred in zip(test_samples, predictions):
        print(f"{text[:40]} → {pred}")

from jobspy import scrape_jobs
from google import genai
import pandas as pd
import tomllib
import json
import os
import time

with open(".streamlit/secrets.toml", "rb") as f:
    secrets = tomllib.load(f)
    API_KEY = secrets["GEMINI_API_KEY"]

client = genai.Client(api_key=API_KEY)

def parse_job_with_ai(job_title, company, location, description, url):
    prompt = f"""
    Z tego tekstu oferty pracy wyciągnij najważniejsze informacje.
    Zwróć wynik jako czysty JSON w formacie pojedynczego obiektu, bez znaczników markdown.
    Format obiektu:
    {{ "Firma": "{company}", "Branża": "...", "Stanowisko": "{job_title}", "Lokalizacja": "{location}", "Wymagania": "...", "Link": "{url}" }}
    
    Ważne zasady:
    - W polu "Lokalizacja" podaj jedno główne miasto w Polsce (np. "Warszawa", "Lublin") lub słowo "Zdalnie".
    - Z tekstu "Opis" wyciągnij 3-4 główne wymagania.
    - Wymyśl lub dopasuj pole "Branża".
    
    Opis oferty:
    {description[:3000]} 
    """
    
    for attempt in range(5):
        try:
            response = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt
            )
            clean_json = response.text.replace('```json\n', '').replace('```', '').strip()
            return json.loads(clean_json)
        except Exception as e:
            error_msg = str(e)
            if '429' in error_msg or 'RESOURCE_EXHAUSTED' in error_msg:
                print(f"Przekroczono limit API. Oczekiwanie 60 sekund... (Próba {attempt + 1}/5)")
                time.sleep(60)
            else:
                print(f"Error AI: {error_msg}")
                return None
    return None

def main():
    print("Start...")
    try:
        jobs = scrape_jobs(
            site_name=["linkedin", "indeed"],
            search_term="junior",
            location="Poland",
            results_wanted=10,
            country_indeed='poland'
        )
    except Exception as e:
        print(f"Error JobSpy: {e}")
        return
        
    print(f"Znaleziono ofert: {len(jobs)}")
        
    if jobs.empty:
        print("Koniec. Brak nowych ofert.")
        return

    new_jobs = []
    
    for index, row in jobs.iterrows():
        title = row.get('title', 'Brak tytułu')
        company = row.get('company', 'Brak')
        location = row.get('location', 'Brak')
        description = row.get('description', '')
        job_url = row.get('job_url', '')
        
        print(f"Procesowanie: {title}")
        
        if pd.isna(description) or not description:
            description = "Brak opisu."
            
        job_data = parse_job_with_ai(title, company, location, str(description), job_url)
        
        if job_data:
            job_data["Link"] = job_url
            new_jobs.append(job_data)
            
        time.sleep(15)
            
    if new_jobs:
        df = pd.DataFrame(new_jobs)
        if os.path.exists('jobs.csv'):
            df.to_csv('jobs.csv', mode='a', header=False, index=False)
        else:
            df.to_csv('jobs.csv', index=False)
        print(f"Zapisano {len(new_jobs)} ofert do pliku.")

if __name__ == "__main__":
    main()
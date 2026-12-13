# Scrapping_Data_App
Application Streamlit : scraping Selenium (Dakar-Auto, Gaaraas), base SQLite,
téléchargement des données brutes (Web Scraper), dashboard et formulaires d'évaluation.

## Lancer
    pip install -r requirements.txt
    streamlit run app.py

## Fichiers
- app.py : front (Streamlit) — thème entreprise, 7 pages (vue d'ensemble, analyse du marché, opportunités, qualité des données, collecte, données brutes, évaluation)
- backend.py : scraping Selenium, nettoyage, base SQLite
- Project___GaaraasAuto-DakarAuto.ipynb : notebook de collecte
- Project_DataCollection.db : base SQLite (tables Dakar_auto et Gaaraas_auto)
- data_no_code/ : CSV bruts obtenus avec Web Scraper

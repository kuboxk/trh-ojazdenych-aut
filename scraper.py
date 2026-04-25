from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import re
import pandas as pd

# Cesta k ChromeDriver
chrome_driver_path = "C:/Users/user/Desktop/School/RStudio/Projekt/chromedriver-win64/chromedriver.exe"

# Nastavenie Chrome
options = webdriver.ChromeOptions()
options.add_argument("--start-maximized")
options.add_argument("--disable-blink-features=AutomationControlled")
options.add_experimental_option("excludeSwitches", ["enable-automation"])

# Spustenie prehliadača
service = Service(chrome_driver_path)
driver = webdriver.Chrome(service=service, options=options)

# Počet strán (najprv test na 5 stránach)
POCET_STRAN = 120
PAUZA_INZERAT = 1.5
PAUZA_STRANA = 3

vsetky_data = []
chyby = 0

print("=" * 80)
print(f"SCRAPOVANIE AAA AUTO - {POCET_STRAN} strán")
print("=" * 80)

for strana in range(1, POCET_STRAN + 1):
    print(f"\n{'='*80}")
    print(f"SPRACÚVAM STRÁNKU {strana} z {POCET_STRAN}")
    print(f"{'='*80}")
    
    url = f"https://www.aaaauto.sk/ojazdene-vozidla?page={strana}"
    driver.get(url)
    time.sleep(5)
    
    # Získame elementy inzerátov
    inzeraty = driver.find_elements(By.CSS_SELECTOR, "#carsGrid > div")
    print(f"Počet inzerátov na stránke {strana}: {len(inzeraty)}")
    
    if len(inzeraty) == 0:
        break
    
    for idx, inzerat in enumerate(inzeraty):
        print(f"\n  [{strana}:{idx+1:2d}] Spracovávam...")
        
        # ----- ZÁKLADNÉ ÚDAJE (JavaScript) -----
        
        # CENA
        cena = None
        try:
            cena_js = driver.execute_script("""
                var inzerat = arguments[0];
                var rows = inzerat.querySelectorAll('.carPrice .carPriceRow');
                for (var i = 0; i < rows.length; i++) {
                    var small = rows[i].querySelector('small');
                    if (small && small.innerText && small.innerText.includes('Cena')) {
                        var h3 = rows[i].querySelector('h3');
                        if (h3) {
                            return h3.innerText;
                        }
                    }
                }
                return null;
            """, inzerat)
            if cena_js:
                cena = int(re.sub(r'[^\d]', '', cena_js))
        except:
            pass
        
        # NÁZOV a ROK
        nazov = None
        rok = None
        try:
            nazov_rok = driver.execute_script("""
                var inzerat = arguments[0];
                var h2 = inzerat.querySelector('.carFeatures h2');
                if (h2) {
                    var link = h2.querySelector('a');
                    var nazov = link ? link.innerText.trim() : null;
                    var span = h2.querySelector('.regular');
                    var rok = span ? span.innerText.trim() : null;
                    return {nazov: nazov, rok: rok};
                }
                return null;
            """, inzerat)
            if nazov_rok:
                if nazov_rok['nazov']:
                    nazov = re.sub(r',\s*\d{4}$', '', nazov_rok['nazov']).replace("\n", " ").strip()
                rok = nazov_rok['rok']
        except:
            pass
        
        # KM
        km = None
        try:
            km_js = driver.execute_script("""
                var inzerat = arguments[0];
                var tags = inzerat.querySelectorAll('.columnsTags li');
                for (var i = 0; i < tags.length; i++) {
                    var text = tags[i].innerText;
                    if (text && text.includes('km')) {
                        return text;
                    }
                }
                return null;
            """, inzerat)
            if km_js:
                km = int(re.sub(r'[^\d]', '', km_js))
        except:
            pass
        
        # PALIVO
        palivo = None
        try:
            palivo_js = driver.execute_script("""
                var inzerat = arguments[0];
                var tags = inzerat.querySelectorAll('.columnsTags li');
                paliva = [
                    'Plug-in Hybrid', 'PHEV', 'MHEV', 'Hybrid',
                    'Electric', 'Elektro', 'E-Drive', 'EV',
                    'Diesel',
                    'Benzín', 'Benzin', 'Petrol',
                    'LPG', 'CNG', 'Ethanol'
                ]
                for (var i = 0; i < tags.length; i++) {
                    var text = tags[i].innerText;
                    for (var j = 0; j < paliva.length; j++) {
                        if (text && text.includes(paliva[j])) {
                            return paliva[j];
                        }
                    }
                }
                return null;
            """, inzerat)
            if palivo_js:
                palivo = palivo_js
        except:
            pass
        
        # ----- DETAIL -----
        
        vykon = None
        karoseria = None
        farba = None
        prevodovka = None
        objem = None
        spotreba = None
        emisie = None
        
        # Získame URL inzerátu
        try:
            link = inzerat.find_element(By.CSS_SELECTOR, "a.fullSizeLink")
            url_inzeratu = link.get_attribute("href")
        except:
            url_inzeratu = None
        
        if url_inzeratu:
            try:
                # Otvoríme detail
                driver.execute_script("window.open(arguments[0]);", url_inzeratu)
                driver.switch_to.window(driver.window_handles[1])
                time.sleep(2.5)
                
                WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.XPATH, "//li[contains(text(), 'Karoséria')]"))
                )
                
                # VÝKON
                try:
                    elem = driver.find_element(By.XPATH, "//li[contains(text(), 'Výkon')]")
                    text = elem.text
                    vykon_text = text.split("\n")[1].strip() if "\n" in text else text.replace("Výkon", "").strip()
                    match = re.search(r'(\d+)\s*kW', vykon_text, re.IGNORECASE)
                    if match:
                        vykon = int(match.group(1))
                except:
                    pass
                
                # KAROSÉRIA
                try:
                    elem = driver.find_element(By.XPATH, "//li[contains(text(), 'Karoséria')]")
                    text = elem.text
                    karoseria = text.split("\n")[1].strip() if "\n" in text else text.replace("Karoséria", "").strip()
                except:
                    pass
                
                # FARBA
                try:
                    elem = driver.find_element(By.XPATH, "//li[contains(text(), 'Farba')]")
                    text = elem.text
                    farba = text.split("\n")[1].strip() if "\n" in text else text.replace("Farba", "").strip()
                except:
                    pass
                
                # PREVODOVKA
                try:
                    elem = driver.find_element(By.XPATH, "//li[contains(text(), 'Prevodovka')]")
                    text = elem.text
                    prevodovka = text.split("\n")[1].strip() if "\n" in text else text.replace("Prevodovka", "").strip()
                except:
                    pass
                
                # OBJEM MOTORA
                try:
                    elem = driver.find_element(By.XPATH, "//li[contains(text(), 'Motor')]")
                    text = elem.text
                    motor_text = text.split("\n")[1].strip() if "\n" in text else text.replace("Motor", "").strip()
                    match = re.search(r'(\d+\.?\d*)', motor_text)
                    if match:
                        objem = int(float(match.group(1)) * 1000)
                except:
                    pass
                
                # SPOTREBA
                try:
                    elem = driver.find_element(By.XPATH, "//li[contains(text(), 'Kombinovaná')]")
                    text = elem.text
                    spotreba_text = text.split("\n")[1].strip() if "\n" in text else text.replace("Kombinovaná", "").strip()
                    match = re.search(r'(\d+\.?\d*)\s*l', spotreba_text, re.IGNORECASE)
                    if match:
                        spotreba = float(match.group(1))
                except:
                    pass
                
                # EMISIE CO₂ (opravené)
                try:
                    # Nájdeme span s textom "Emisie"
                    emisie_span = driver.find_element(By.XPATH, "//span[contains(text(), 'Emisie')]")
                    parent = emisie_span.find_element(By.XPATH, "..")
                    strong = parent.find_element(By.CSS_SELECTOR, "strong")
                    match = re.search(r'(\d+)\s*g', strong.text, re.IGNORECASE)
                    if match:
                        emisie = int(match.group(1))
                except:
                    # Alternatívny spôsob
                    try:
                        strong_elements = driver.find_elements(By.XPATH, "//strong[contains(text(), 'g/km')]")
                        for strong in strong_elements:
                            match = re.search(r'(\d+)\s*g', strong.text, re.IGNORECASE)
                            if match:
                                emisie = int(match.group(1))
                                break
                    except:
                        pass
                
                # Zatvoríme detail
                driver.close()
                driver.switch_to.window(driver.window_handles[0])
                time.sleep(1)
                
            except Exception as e:
                chyby += 1
                if len(driver.window_handles) > 1:
                    driver.close()
                    driver.switch_to.window(driver.window_handles[0])
                time.sleep(1)
        
        # Výpis
        print(f"    Cena: {cena} €")
        print(f"    Názov: {nazov}")
        print(f"    Rok: {rok}")
        print(f"    Km: {km}")
        print(f"    Palivo: {palivo}")
        print(f"    Výkon: {vykon} kW")
        print(f"    Karoséria: {karoseria}")
        print(f"    Farba: {farba}")
        print(f"    Prevodovka: {prevodovka}")
        print(f"    Objem: {objem} ccm")
        print(f"    Spotreba: {spotreba} l/100km")
        print(f"    Emisie CO₂: {emisie} g/km")
        
        # Uloženie
        vsetky_data.append({
            'nazov': nazov,
            'cena': cena,
            'rok': rok,
            'km': km,
            'palivo': palivo,
            'vykon_kW': vykon,
            'karoseria': karoseria,
            'farba': farba,
            'prevodovka': prevodovka,
            'objem_ccm': objem,
            'spotreba_l100km': spotreba,
            'emisie_co2_gkm': emisie
        })
        
        time.sleep(PAUZA_INZERAT)
    
    print(f"\n--- Stránka {strana} hotová, celkovo {len(vsetky_data)} záznamov ---")
    time.sleep(PAUZA_STRANA)

driver.quit()

# Uloženie
df = pd.DataFrame(vsetky_data)

for col in ['cena', 'rok', 'km', 'vykon_kW', 'objem_ccm', 'spotreba_l100km', 'emisie_co2_gkm']:
    df[col] = pd.to_numeric(df[col], errors='coerce')

df = df.dropna(subset=['cena', 'rok'], how='all')

print("\n" + "=" * 80)
print("VÝSLEDOK SCRAPOVANIA")
print("=" * 80)
print(f"Celkový počet získaných inzerátov: {len(df)}")
print(f"Počet chýb pri detailoch: {chyby}")
print("\nUkážka prvých 10 inzerátov:")
print(df.head(10))

df.to_csv("aaaauto_data_complete.csv", index=False, encoding="utf-8-sig")
print(f"\nDáta boli uložené do 'aaaauto_data_complete.csv'")